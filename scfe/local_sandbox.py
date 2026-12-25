"""CPU Blender in a disposable, unprivileged Linux x86-64 chroot."""
import ctypes
import errno
import functools
import os
from pathlib import Path
import platform
import re
import resource
import shutil
import stat
import subprocess
import sys
import tempfile


def copy_runtime_file(src, dst):
    shutil.copyfile(src, dst)
    os.chmod(dst, 0o555 if os.access(src, os.X_OK) else 0o444)
    return dst


@functools.lru_cache(maxsize=1)
def runtime(executable):
    if os.geteuid() or platform.machine() != "x86_64":
        raise OSError("The chroot backend requires Linux x86-64 and root for setup.")
    if not (executable.parent / "4.5/scripts").is_dir() or not (executable.parent / "lib").is_dir():
        raise OSError("Use the dedicated unpacked Blender 4.5 distribution for the chroot runtime.")
    import pyseccomp  # Verify the optional dependency before copying Blender.
    # Keep this private template alive for the duration of this runner process.
    storage = tempfile.TemporaryDirectory(prefix="scfe-blender-")
    base = Path(storage.name) / "root"
    blender = base / "opt/blender"
    shutil.copytree(executable.parent, blender, symlinks=True, copy_function=copy_runtime_file)
    for directory in (blender, *blender.rglob("*")):
        if not directory.is_symlink() and directory.is_dir():
            directory.chmod(0o755)
    binaries = {executable, *(p.resolve() for p in executable.parent.rglob("*.so*") if p.is_file())}
    libs = set()
    for binary in binaries:
        listing = subprocess.run(["ldd", str(binary)], capture_output=True, text=True)
        libs.update(Path(p) for p in re.findall(r"(/[^\s()]+)", listing.stdout))
    for lib in libs:
        if lib.is_file() and not lib.resolve().is_relative_to(executable.parent):
            dst = base / str(lib).lstrip("/")
            dst.parent.mkdir(exist_ok=True, parents=True)
            copy_runtime_file(lib, dst)
    return storage, base


# The worker inherits only standard streams. Permit file and memory operations
# inside its private root, timers and CPU threads. All other syscalls default
# to ENOSYS (also allowing glibc to fall back from clone3 to filtered clone).
SYSCALLS = """
read write readv writev pread64 pwrite64 preadv pwritev close close_range
open openat access faccessat faccessat2 stat lstat fstat newfstatat statx
lseek getdents getdents64 getcwd chdir readlink readlinkat getxattr lgetxattr fgetxattr
mkdir mkdirat rmdir unlink unlinkat rename renameat renameat2 ftruncate truncate
fcntl flock fsync fdatasync statfs fstatfs umask utimensat dup dup2 dup3
pipe pipe2 poll ppoll select pselect6 epoll_create1 epoll_ctl epoll_wait eventfd2
mmap mprotect munmap mremap madvise brk msync mincore membarrier
getpid gettid getppid getuid geteuid getgid getegid getgroups
rt_sigaction rt_sigprocmask rt_sigreturn rt_sigtimedwait sigaltstack
futex set_robust_list set_tid_address rseq arch_prctl getrandom
sched_getaffinity sched_yield sched_getparam sched_getscheduler getcpu
clock_gettime clock_getres clock_nanosleep nanosleep gettimeofday time times
getrusage getrlimit uname sysinfo restart_syscall execve exit exit_group
"""


def exec_worker(root, name, flags):
    import pyseccomp as sec
    rules = sec.SyscallFilter(defaction=sec.ERRNO(errno.ENOSYS))
    for call in SYSCALLS.split():
        rules.add_rule(sec.ALLOW, call)
    # Permit only pthread-style clones (no namespaces, fork or separate process).
    thread_flags = 0x3d0f00  # glibc CLONE_VM|FS|FILES|SIGHAND|THREAD|SYSVSEM|SETTLS|*_TID
    rules.add_rule(sec.ALLOW, "clone", sec.Arg(0, sec.EQ, thread_flags))
    rules.add_rule(sec.ALLOW, "tgkill", sec.Arg(0, sec.EQ, os.getpid()))
    rules.add_rule(sec.ALLOW, "prlimit64", sec.Arg(0, sec.EQ, 0))
    for call in ("socket", "socketpair", "connect"):
        rules.add_rule(sec.ERRNO(errno.EPERM), call)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise OSError(ctypes.get_errno(), "cannot set no_new_privs")
    os.chroot(root)
    os.chdir("/work")
    os.setgroups([])
    os.setresgid(65534, 65534, 65534)
    os.setresuid(65534, 65534, 65534)
    for kind, limit in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 900),
                        (resource.RLIMIT_AS, 16 << 30), (resource.RLIMIT_FSIZE, 512 << 20),
                        (resource.RLIMIT_NPROC, 256)):
        _, hard = resource.getrlimit(kind)
        cap = limit if hard == resource.RLIM_INFINITY else min(limit, hard)
        resource.setrlimit(kind, (cap, cap))
    rules.load()
    program = "/opt/blender/" + name
    os.execve(program, [program, *flags], {"HOME": "/tmp", "TMPDIR": "/tmp", "LANG": "C",
                                            "LD_LIBRARY_PATH": "/opt/blender/lib",
                                            "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "2"})


def run(work, executable, flags, log, *, timeout=900):
    _, template = runtime(executable)
    with tempfile.TemporaryDirectory(prefix="scfe-scene-") as tmp:
        root = Path(tmp) / "root"
        # Only immutable, root-owned runtime files share inodes across jobs.
        shutil.copytree(template, root, symlinks=True, copy_function=os.link)
        root.chmod(0o755)
        (root / "tmp").mkdir()
        os.chown(root / "tmp", 65534, 65534)
        inside = root / "work"
        shutil.copytree(work, inside, copy_function=shutil.copyfile,
                        ignore=shutil.ignore_patterns("blender.log"))
        inside.chmod(0o1777)
        for path in inside.rglob("*"):
            path.chmod(0o755 if path.is_dir() else 0o644)
        result = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()),
                                 str(root), executable.name, *flags], stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT, timeout=timeout, cwd=tmp,
                                env={"PATH": "/usr/bin:/bin", "LANG": "C"})
        if result.returncode:
            return result
        for path in inside.rglob("*"):
            info = path.lstat()
            if not (stat.S_ISDIR(info.st_mode) or
                    (stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
                raise ValueError("Unsupported file in isolated Blender output.")
        # The child has exited and cannot leave a separate process running.
        for path in inside.iterdir():
            if path.name in ("input", "bridge.py", "build_scene.py", "export.py", "job.json", "blender.log"):
                continue
            if path.is_dir():
                shutil.copytree(path, work / path.name, dirs_exist_ok=True, copy_function=shutil.copyfile)
            else:
                shutil.copyfile(path, work / path.name)
        return result


if __name__ == "__main__":
    exec_worker(sys.argv[1], sys.argv[2], sys.argv[3:])

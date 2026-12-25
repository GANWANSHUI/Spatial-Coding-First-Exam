# Sample data credits

The observations and derived evaluation targets in this directory are provided under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The Apache license at the repository root applies to project code. Keep the source credits and dataset terms with copies or adaptations.

- **GraspNet-1Billion**, GraspNet team, MVIG, Shanghai Jiao Tong University. The five RGB images come from scene 0136 of the RealSense test split. Spatial Coding First Exam selects the views, converts depth to metres, remaps the object IDs to tabletop48 and supplies validity masks. [Dataset and license](https://graspnet.net/datasets.html).
- **nuScenes**, Motional (originally nuTonomy), Caesar et al., CVPR 2020. The five front-camera images come from scene-0560. Spatial Coding First Exam selects the views and supplies single-sweep projected depth, benchmark-specific 2D semantic labels and validity masks. The additional nuScenes dataset terms apply. [Dataset](https://www.nuscenes.org/nuscenes) · [Terms of use](https://www.nuscenes.org/terms-of-use).

Each scene's source record and task manifests identify the selected frames and observation order under `examples/`.

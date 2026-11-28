# Experimental Log (demo, fictional — replace me)

## Setup
- Backbone: DeiT-Small / DeiT-Base, pretrained on ImageNet-1K.
- Hardware: 8 x A100-40GB.
- Training: 100 epochs fine-tuning with the proposed budget-aware objective.
- Baselines: DynamicViT, EViT, A-ViT, ToMe (all re-run with the same recipe).

## Main results (ImageNet-1K, top-1 accuracy %)

| Method            | FLOPs (G) | Top-1 |
| ----------------- | --------- | ----- |
| DeiT-S (baseline) | 4.6       | 79.8  |
| DynamicViT        | 3.0       | 79.3  |
| EViT              | 3.0       | 79.5  |
| ToMe              | 3.0       | 79.6  |
| **Ours**          | 3.0       | **80.2** |
| **Ours**          | 2.1       | **78.9** |

## Ablations
- Replace token merging with hard dropping: -0.6 top-1 at 3.0 GFLOPs.
- Remove the budget-aware objective (train at a single ratio): -0.4 top-1 when
  evaluated at other budgets.
- Gating network adds 0.02 GFLOPs and 0.3M parameters.

## Transfer learning
- VTAB-1k average over 19 tasks: 3.0 GFLOPs model improves +0.8 over EViT.
- COCO object detection (Mask R-CNN): +0.4 AP box over ToMe at similar FLOPs.

## Qualitative observations
- Pruning ratio increases in deeper layers (from ~10% in layer 3 to ~45% in layer 10).
- Images with cluttered scenes keep more tokens; images with large sky regions prune
  aggressively, which matches the motivation.

## Limitations / failure cases
- Small objects in crowded scenes can be pruned too early; accuracy drops on
  COCO-style detection for objects smaller than 16x16 pixels.
- Gains are smaller for ConvNeXt-style hybrid models.

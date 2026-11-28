# Idea (demo, fictional — replace me)

**Working title:** Adaptive Token Pruning for Efficient Vision Transformers

## Problem
Vision Transformers (ViTs) achieve strong accuracy but are expensive at inference
because every image is processed with the same fixed token grid, even though most
images contain large uniform regions (sky, walls, background) that contribute little
to the final prediction.

## Key observation
In a pretrained ViT, attention maps show that a small subset of tokens receives most
of the attention mass. Many background tokens can be merged or dropped in early layers
with little accuracy loss, but the optimal pruning ratio differs across images and
layers.

## Proposed method
1. A lightweight gating network predicts, per layer, a token-keep ratio from the
   current token features.
2. Tokens are ranked by a learned importance score; low-score tokens are merged with
   their nearest kept neighbour instead of being discarded, preserving information.
3. A budget-aware training objective lets the model trade accuracy for FLOPs at
   inference time with a single set of weights.

## Expected contributions
- A input-adaptive token pruning/merging scheme for ViTs.
- A single model that supports multiple compute budgets at inference.
- Empirical evidence that adaptive pruning outperforms fixed-ratio pruning at the
  same FLOPs on ImageNet-1K and transfer benchmarks.

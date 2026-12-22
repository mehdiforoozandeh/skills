# Lenses

A lens is one way to look. Each one asks what the baseline from the census does not
explain. Pick the lenses in the charter; add one when a lead opens it.

## General lenses (any omics matrix of samples by features)

| Lens | Look at | A lead looks like |
|---|---|---|
| Residuals | data minus the baseline prediction | features or samples whose residual stays large after the noise floor |
| Outlier samples | per-sample agreement with the baseline, as robust z-scores | a sample or group far off in every modality, and what they share |
| Outlier features | features with extreme variance, sparsity or tail shape for their class | a feature class that breaks its class's law |
| Low-rank directions | principal or factor directions after the mean | a direction no covariate explains |
| Discordance | two modalities that usually agree | features where they disagree, consistently across samples |
| Rare combinations | joint states of several modalities, counted against independence | a combination far more or far less common than expected |
| Associations | each feature set against annotations | enrichment that survives the matched control set |
| Scale | the same statistic at several resolutions | an effect that appears or flips at one scale |
| Dose and gradient | a statistic along a natural order (time, depth, distance, expression level) | a threshold, a non-monotone curve or a plateau |
| Symmetry | quantities that should be symmetric (strands, alleles, homologs, sexes) | a consistent asymmetry |
| Missing pieces | what is never observed though the model predicts it | a structured absence |
| Global level | a sample's total signal against its depth and its peers, before per-sample normalization | a sample-wide gain or loss that per-sample cutoffs hide |

## Epigenomic lenses (tracks over the genome)

| Lens | Look at | A lead looks like |
|---|---|---|
| Cell-specific residual | a track minus the cross-cell mean and its main directions | regions active in only one cell type or lineage, and their sequence |
| Mark combinations | co-occurrence of marks in a bin or a window | a combination outside the known chromatin states, or a known one in an unexpected place |
| Accessibility without marks | accessible regions with no active histone mark, and the reverse | a class of sites with a shared motif or position |
| Domains and boundaries | broad-mark domains, their edges and their widths | edges that sit on a feature class, or domains that differ by cell type |
| Distance decay | correlation of marks against genomic distance | a length scale that differs between cell types or regions |
| Gene structure | signal along gene bodies, promoters, exon and intron edges | a shape that tracks gene length, expression or a gene class |
| Repeats | signal over repeat families, after mappability control | a family marked in one lineage and not in others |
| Sequence | k-mer or motif enrichment at a lead's regions against matched background | a motif that explains a cell-specific set |
| Sex and dosage | chrX, chrY and copy-number regions | dosage effects beyond copy number |
| Replicate disagreement | biological replicates that differ more than the noise floor | regions that vary between donors |
| Imprinting and alleles | allele-specific signal where phased reads exist | parent-of-origin patterns |

## Speed

A lens is a fast statistic: a correlation, a ratio, a permutation, a rank test, a small
linear model. Run it from the cache in minutes. When a lens needs a model fit, fit on the
discovery chromosomes or samples and score on others in the discovery set.

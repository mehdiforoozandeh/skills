# Boring explanations to rule out

The critic tests each one that applies with data. A lead that one of them explains is
dead, and its row says which.

## Any omics data

- **Depth or library size.** Redo the statistic with depth matched or subsampled.
- **Batch, lab or platform.** Test within one batch. If the effect lives only between
  batches that also differ in biology, the lead is confounded; say so.
- **Processing.** The same raw data processed another way (filters, aligner, duplicates)
  must keep the effect. Where you can, run it as a designed arm on the same reads.
- **Defective rows.** A truncated track, a reprocessed file with a scale gap, or a
  mislabeled sample. Check the known defects in the charter first.
- **Sample count.** A statistic that changes with the number of samples (a "unique to
  one sample" share rises as samples get fewer). Compare at equal sample counts.
- **Thresholds.** A call that depends on the cutoff (a top-5% quota against a peak
  caller). Show the effect over a range of cutoffs.
- **Composition.** A mix of cell types or a tumor fraction can make a sample look new.
- **Selection.** The lead's samples or features were picked by the same statistic that
  shows the effect (circular analysis). Use a split.
- **Multiple looks.** The count in `leads.tsv` is the denominator. Use a permutation null
  over the whole procedure, or a false discovery rate over all looks.
- **Regression to the mean.** Extremes picked in one measurement move back in the next.
  Confirm on a replicate or the confirmation set.
- **Annotation bias.** An enrichment needs a matched background: same GC, length,
  mappability and distance to genes.
- **A known effect.** Check the literature before calling it new.

## Sequencing-based genomic data

- **Mappability and blacklists.** Low-mappability and blacklisted regions pile up reads.
- **GC content and fragment bias.** Compare with a GC-matched control set.
- **Copy number.** Amplified regions raise every track of a sample; normalize to the
  input control or a copy-number estimate.
- **A bias shared by every assay of one sample.** Copy number, or ChIP pulling down open
  chromatin, makes assays of one cell agree for technical reasons. Any cross-assay lead
  must also be tested with the input control in place of the second assay.
- **Cell identity.** Misidentified or aneuploid cell lines.
- **Control tracks.** An effect that the input control also shows is not biology.
- **Duplicates and saturation.** At the strongest sites, duplicate removal saturates the
  count.
- **Assembly and annotation versions.** Coordinates from mixed versions shift features.
- **Sex.** Pooled sexes give chrX and chrY patterns that are dosage, not regulation.

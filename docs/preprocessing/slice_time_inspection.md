# slice_time inspection scripts

Source: `src/preprocessing/slice_time/inspection/`

## Purpose

One-off exploratory tools that read Philips rs-fMRI DICOM headers to figure out
how slice timing information is stored — the prerequisite for implementing
slice-time correction. They were written against a single real ADNI scan
(`136_S_4269`, series `I264214`) and are not part of the production pipeline.
The logic they establish (slice order from `TriggerTime`, private tag
`(0x2001,0x100a)`) is replicated automatically by the `DETECT_SLICE_ORDER`
process (see [slice_timing.md](slice_timing.md)).

All four scripts share a common DICOM glob:

```
data/ADNI/136_S_4269/Resting_State_fMRI/2011-10-31_09_47_22.0/I264214/*.dcm
```

## Files

### voulume_prop.py

Counts files and reports the distinct values of two tags.

| Tag | Purpose |
|---|---|
| `slice_number_mr` `(0x2001,0x100a)` | how many distinct slice numbers exist |
| `TemporalPositionIdentifier` `(0020,0100)` | how many distinct volumes exist (or "NOT POPULATED") |

*Parameters*: none (hardcoded glob). *Output*: printed counts + unique values.

### single_voulume_prop.py

Isolates the slices belonging to volume 1 (`TemporalPositionIdentifier == '1'`),
sorts them by `slice_number_mr`, and prints each slice's `slice_location`,
`acquisition_time`, and `trigger_time`.

*Parameters*: none. *Output*: per-slice printout for one volume.

### acquisition_triggerTime.py

Reads every DICOM in the series, collects `InstanceNumber`, `slice_number_mr`,
`slice_location`, `acquisition_time`, `trigger_time`, `temporal_position`, sorts
by `slice_number_mr`, and prints them.

*Parameters*: none. *Output*: per-slice printout for the whole series.

### philip_tag.py

Reads a single DICOM and prints every **private** tag. Philips stores per-slice
timing in private tags, so this was used to locate the relevant ones (leading to
`(0x2001,0x100a)`).

*Parameters*: none (single hardcoded file). *Output*: private-tag dump.

## Dependencies

- `pydicom` (read DICOM headers).
- `glob`, `warnings` (stdlib). `warnings.filterwarnings("ignore")` silences
  pydicom deprecation warnings.

## Caveats

- Hardcoded absolute-ish relative paths and subject/series IDs — exploratory
  only, not parameterized.
- Output is human-readable prints, not machine-readable files. The production
  `DETECT_SLICE_ORDER` process writes `slice_order.txt` / `tr.txt` instead.

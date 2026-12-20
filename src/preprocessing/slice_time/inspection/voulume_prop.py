import pydicom
import glob
import warnings
warnings.filterwarnings("ignore")

files = glob.glob("../../../../data/ADNI/000_S_0001/Resting_State_fMRI/2000-01-01_00_00_00.0/I000001/*.dcm")
print(f"Total files: {len(files)}")

records = []
for f in files:
    d = pydicom.dcmread(f, stop_before_pixels=True)
    records.append({
        "file": f,
        "instance_number": d.get("InstanceNumber"),
        "slice_number_mr": d.get((0x2001, 0x100a)).value if (0x2001, 0x100a) in d else None,
        "slice_location": d.get("SliceLocation"),
        "acquisition_time": d.get("AcquisitionTime"),
        "trigger_time": d.get("TriggerTime"),
        "temporal_position": d.get("TemporalPositionIdentifier"),
    })

# how many unique slices and unique timepoints are there?
unique_slices = set(r["slice_number_mr"] for r in records)
unique_temporal = set(r["temporal_position"] for r in records)
print(f"Unique slice_number_mr values: {sorted(unique_slices)}")
print(f"Unique temporal_position values: {sorted(unique_temporal) if None not in unique_temporal else 'NOT POPULATED'}")

import pydicom
import glob
import warnings
warnings.filterwarnings("ignore")

files = glob.glob("../../../../data/ADNI/000_S_0001/Resting_State_fMRI/2000-01-01_00_00_00.0/I000001/*.dcm")

records = []
for f in files:
    d = pydicom.dcmread(f, stop_before_pixels=True)
    records.append({
        "file": f,
        "instance_number": d.get("InstanceNumber"),
        "slice_number_mr": int(d.get((0x2001, 0x100a)).value) if (0x2001, 0x100a) in d else None,
        "slice_location": d.get("SliceLocation"),
        "acquisition_time": d.get("AcquisitionTime"),
        "trigger_time": d.get("TriggerTime"),
        "temporal_position": d.get("TemporalPositionIdentifier"),
    })

# isolate just volume 1 (temporal_position == '1')
vol1 = [r for r in records if r["temporal_position"] == '1']
vol1.sort(key=lambda r: r["slice_number_mr"])

print(f"Slices in volume 1: {len(vol1)}")
for r in vol1:
    print(r["slice_number_mr"], r["slice_location"], r["acquisition_time"], r["trigger_time"])

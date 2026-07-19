import pydicom
import glob
import warnings
warnings.filterwarnings("ignore")

files = glob.glob("../../../../data/ADNI/136_S_4269/Resting_State_fMRI/2011-10-31_09_47_22.0/I264214/*.dcm")

records = []
for f in files:
    ds = pydicom.dcmread(f, stop_before_pixels=True)
    records.append({
        "file": f,
        "instance_number": ds.get("InstanceNumber"),
        "slice_number_mr": ds.get((0x2001, 0x100a)).value if (0x2001, 0x100a) in ds else None,
        "slice_location": ds.get("SliceLocation"),
        "acquisition_time": ds.get("AcquisitionTime"),
        "trigger_time": ds.get("TriggerTime"),
        "temporal_position": ds.get("TemporalPositionIdentifier"),
    })

records.sort(key=lambda r: r["slice_number_mr"])
for r in records:
    print(r["slice_number_mr"], r["slice_location"], r["acquisition_time"], r["trigger_time"])

import pydicom

ds = pydicom.dcmread("../../../../data/ADNI/000_S_0001/Resting_State_fMRI/2000-01-01_00_00_00.0/I000001/ADNI_000_S_0001_MR_Resting_State_fMRI_br_raw_20000101000000000_1_S000001_I000001.dcm")
# Philips stores per-slice timing info in private tags — dump everything private to find it
for elem in ds:
    if elem.tag.is_private:
        print(elem.tag, elem.description(), elem.value)

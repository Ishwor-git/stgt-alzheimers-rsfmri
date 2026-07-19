import pydicom

ds = pydicom.dcmread("../../../../data/ADNI/136_S_4269/Resting_State_fMRI/2011-10-31_09_47_22.0/I264214/ADNI_136_S_4269_MR_Resting_State_fMRI_br_raw_20111101160640903_1460_S127663_I264214.dcm")
# Philips stores per-slice timing info in private tags — dump everything private to find it
for elem in ds:
    if elem.tag.is_private:
        print(elem.tag, elem.description(), elem.value)

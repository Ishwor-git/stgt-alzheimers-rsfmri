#!/usr/bin/env bash

set -euo pipefail

INPUT_DIR="../../data/ADNI"
OUTPUT_DIR="../../data/ADNI_NIFTI"

mkdir -p "$OUTPUT_DIR"

# Find all directories containing DICOM files
find "$INPUT_DIR" -type f -name "*.dcm" -printf "%h\n" | sort -u | while read -r dcm_dir
do

    # Extract subject ID
    subject=$(echo "$dcm_dir" | awk -F'/' '{print $(NF-3)}')
    output_subject="$OUTPUT_DIR/$subject"

    mkdir -p "$output_subject"

    echo "================================="
    echo "Subject : $subject"
    echo "Input   : $dcm_dir"
    echo "Output  : $output_subject"

    dcm2niix \
        -z y \
        -b y \
        -ba y \
        -f "${subject}_rest" \
        -o "$output_subject" \
        "$dcm_dir"

done
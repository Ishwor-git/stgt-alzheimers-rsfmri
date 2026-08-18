// Spatial normalization to MNI152 (SPM12 OldNorm).
// Estimates the warps from the mean realigned EPI to the SPM EPI template
// (resources/EPI.nii) and resamples all realigned volumes onto the template
// grid (91x109x91 at 2mm) so they align voxel-for-voxel with the Schaefer
// atlas. Writes the sn.mat for reproducibility.

process NORMALIZE {

    tag { subject_id }

    publishDir "$params.output_dir", mode: 'copy', overwrite: true,
        saveAs: { it.toString().matches(/^sn_.*\.mat$/) ? "${subject_id}/normalize/${it}" : null }

    input:
    tuple val(subject_id), path(realigned), path(mean_img)
    path epi_template

    output:
    tuple val(subject_id), path("wra*_rest*.nii", arity: '1..*'), emit: normalized

    script:
    """
    printf '%s\\n' ${realigned} > files.txt

    cat > normalize.m <<'EOF'
    fid = fopen('files.txt', 'r');
    names = {};
    while true
        line = fgetl(fid);
        if ~ischar(line), break, end
        names{end + 1} = strtrim(line);
    end
    fclose(fid);

    VG = spm_vol('${epi_template.name}');
    VF = spm_vol('${mean_img.name}');
    spm_normalise(VG, VF, 'sn_${subject_id}.mat');

    flags = struct('interp', 4, 'wrap', [0 0 0], ...
        'vox', [NaN NaN NaN], 'bb', [NaN NaN NaN; NaN NaN NaN]);
    spm_write_sn(char(names), 'sn_${subject_id}.mat', flags);
    EOF

    export MCR_CACHE_ROOT=/tmp/.mcr

    /opt/spm12/spm12 script normalize.m
    """
}
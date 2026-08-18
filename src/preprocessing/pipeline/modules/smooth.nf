// Spatial smoothing (SPM12 spm_smooth, 8mm FWHM Gaussian).
// Input is the normalized 4D NIfTI (or its per-volume 3D files); smoothing
// is applied volume-by-volume so a 4D output is produced either way.

process SMOOTH {

    tag { subject_id }

    input:
    tuple val(subject_id), path(warped)

    output:
    tuple val(subject_id), path("swra*_rest*.nii", arity: '1..*'), emit: smoothed

    script:
    """
    printf '%s\\n' ${warped} > files.txt

    cat > smooth.m <<'EOF'
    fid = fopen('files.txt', 'r');
    names = {};
    while true
        line = fgetl(fid);
        if ~ischar(line), break, end
        names{end + 1} = strtrim(line);
    end
    fclose(fid);

    P = spm_vol(char(names));
    for i = 1:numel(P)
        spm_smooth(P(i), spm_file(deblank(names{i}), 'prefix', 's'), [8 8 8]);
    end
    EOF

    export MCR_CACHE_ROOT=/tmp/.mcr

    /opt/spm12/spm12 script smooth.m
    """
}
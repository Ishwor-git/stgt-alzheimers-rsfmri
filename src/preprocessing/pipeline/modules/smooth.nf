// Spatial smoothing (SPM12 spm_smooth, 6mm FWHM Gaussian).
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

    % Smooth each (4D or 3D) input volume as a whole. SPM writes the
    % normalized output as a single 4D file, so index the file list (not the
    % per-volume vol array) to avoid an out-of-bounds names{i} lookup.
    for i = 1:numel(names)
        fn = names{i};
        spm_smooth(char(fn), spm_file(deblank(fn), 'prefix', 's'), [6 6 6]);
    end
    EOF

    export MCR_CACHE_ROOT=/tmp/.mcr

    /opt/spm12/spm12 script smooth.m
    """
}
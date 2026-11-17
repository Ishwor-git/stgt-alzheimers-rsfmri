// Band-pass filtering of the ROI time series (0.01-0.1 Hz, 2nd-order
// Butterworth applied with filtfilt for zero phase). Written as an npz with
// the 'roi_timeseries' key (N x T) and the 'tr' key (seconds), consumed by the
// model pipeline.

process BANDPASS {

    tag { subject_id }

    publishDir "$params.output_dir", mode: 'copy', overwrite: true,
        saveAs: { it.toString().matches(/^roi_timeseries_filtered\.npz$/) ? "${subject_id}/${it}" : null }

    input:
    tuple val(subject_id), path(npy), path(tr)

    output:
    tuple val(subject_id), path("roi_timeseries_filtered.npz"), emit: filtered

    script:
    """
    python3 - <<'EOF'
    import numpy as np
    from scipy.signal import butter, filtfilt

    ts = np.load('roi_timeseries.npy')
    with open('tr.txt') as fh:
        tr = float(fh.read())
    fs = 1.0 / tr
    nyq = fs / 2.0
    # The high cutoff cannot exceed the Nyquist frequency. ADNI rs-fMRI has
    # mixed TRs; for TR ~6 s the Nyquist (~0.083 Hz) is below the nominal
    # 0.1 Hz ceiling, so cap at 0.95*nyq to keep the band physically valid.
    hi = min(0.1, 0.95 * nyq)
    if hi <= 0.01:
        filtered = ts
    else:
        b, a = butter(2, [0.01 / nyq, hi / nyq], btype='band')
        padlen = min(3 * max(len(b), len(a)), ts.shape[1] - 1)
        filtered = np.stack([
            filtfilt(b, a, ts[i], padlen=padlen) for i in range(ts.shape[0])
        ])
    # TR (seconds, from the DICOM headers) is saved alongside the series: the
    # model resamples every scan to a common TR before windowing.
    np.savez_compressed('roi_timeseries_filtered.npz', roi_timeseries=filtered, tr=tr)
    EOF
    """
}
$out_dir = 'build';
$aux_dir = 'build';
# Glossaries: build the abbreviation (acn->acr), main (glo->gls) and symbol (slo->sls) lists.
add_cus_dep('acn', 'acr', 0, 'run_makeglossaries');
add_cus_dep('glo', 'gls', 0, 'run_makeglossaries');
add_cus_dep('slo', 'sls', 0, 'run_makeglossaries');
sub run_makeglossaries {
    my ($base, $path) = fileparse($_[0]);
    return system "makeglossaries -d '$path' '$base'";
}
push @generated_exts, qw(acn acr alg glo gls glg slo sls slg ist);

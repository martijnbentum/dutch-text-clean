from dutch_text_clean import clean


def test_sentence_punctuation_and_ellipsis_are_removed():
    for text, label in (('aan.', 'aan'), ('aan?', 'aan'), ('hè?', 'hè'),
        ('uh...', 'uh'), ('ja!', 'ja'), ('ja…', 'ja')):
        assert clean.clean_dutch_cgn_word(text) == (label, ())


def test_clitics_are_kept():
    for text in ("da's", "'t", "z'n", "'tzelfde", "'ns"):
        assert clean.clean_dutch_cgn_word(text + '.') == (text, ())


def test_labels_are_lowercased_and_markers_kept():
    assert clean.clean_dutch_cgn_word('Xxx.') == ('xxx', ())
    assert clean.clean_dutch_cgn_word('ggg') == ('ggg', ())
    assert clean.clean_dutch_cgn_word('Amsterdam.') == ('amsterdam', ())


def test_star_codes_are_returned():
    assert clean.clean_dutch_cgn_word('tomorrow*v') == ('tomorrow', ('*v',))
    assert clean.clean_dutch_cgn_word('uitges*a.') == ('uitges', ('*a',))
    assert clean.clean_dutch_cgn_word('uh*x...') == ('uh', ('*x',))
    assert clean.clean_dutch_cgn_word('mmm*x?') == ('mmm', ('*x',))


def test_several_tokens_stay_one_label():
    assert clean.clean_dutch_cgn_word('ja ja.') == ('ja ja', ())
    assert clean.clean_dutch_cgn_word('ggg. xxx.') == ('ggg xxx', ())
    assert clean.clean_dutch_cgn_word('xxx*x ggg') == ('xxx ggg', ('*x',))


def test_digits_dashes_and_apostrophes_are_kept():
    for text in ('d66', 'g8-top', 'mond-', "collega's", "a4'tje"):
        assert clean.clean_dutch_cgn_word(text) == (text, ())


def test_empty_after_cleaning():
    assert clean.clean_dutch_cgn_word('...') == ('', ())
    assert clean.clean_dutch_cgn_word('') == ('', ())


def test_non_lexical():
    for label in ('xxx', 'ggg', 'uh', 'uhm', 'mmm', 'mm-hu', 'ggg xxx'):
        assert clean.is_non_lexical(label)
    for label in ('ja', 'oh', 'ja uh', ''):
        assert not clean.is_non_lexical(label)


def test_partial():
    assert clean.is_partial('mond-')
    assert clean.is_partial('-zeer')
    assert not clean.is_partial('g8-top')
    assert not clean.is_partial('mm-hu')

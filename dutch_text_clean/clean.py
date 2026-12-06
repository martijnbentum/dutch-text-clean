from . import cgn_utils
import re
import string
import unicodedata

def clean_dutch_cgn(text):
    "Minimal Dutch + CGN-ish cleaning: keep apostrophe clitics and keep EOL markers"
    text = normalize_unicode(text)
    text = normalize_quotes_dashes(text)
    text = normalize_ellipsis_to_eol(text)
    tokens = remove_cgn_codes_from_tokens(text.split(), cgn_utils.star_list)
    tokens = expand_clitic_tokens(tokens, cgn_utils.cgn_clitic_map)
    tokens = remove_unwanted_tokens(tokens, cgn_utils.remove_words)
    text = ' '.join(tokens)
    text = keep_allowed_chars(text)
    text = remove_non_word_dashes(text)
    text = lowercase(text)
    text = normalize_whitespace(text)
    text = collapse_multiple_eols(text)
    return text

def clean_dutch_cgn_word(text, keep_case=False, keep_codes=False):
    '''Clean the label of one CGN word interval (e.g. an AWD word tier).
    text:        interval text; usually one word, sometimes several tokens
    keep_case:   keep capitals (CGN capitalises names, not sentence
                 starts); markers and filled pauses are still lowercased
    keep_codes:  leave each token's star code on its label (tomorrow*v)

    Unlike clean_dutch_cgn, which cleans sentences, sentence punctuation
    and ellipses are removed, clitics are not expanded and markers or
    filled pauses are kept, so the label still names the interval.
    Returns (label, codes): the label with tokens joined by a space
    (lowercase unless keep_case), and a tuple with the CGN star code of
    each token that had one (e.g. '*v' for a foreign word), in token order.
    '''
    text = normalize_quotes_dashes(normalize_unicode(text))
    labels, codes = [], []
    for token in text.split():
        label, code = clean_cgn_word_token(token, keep_case=keep_case)
        if label and code and keep_codes: label += code
        if label: labels.append(label)
        if code: codes.append(code)
    return ' '.join(labels), tuple(codes)


def clean_cgn_word_token(token, star_list=None, keep_case=False):
    '''Return (label, code) for one token; code is its star code or None.
    '''
    if star_list is None: star_list = cgn_utils.star_list
    token = token.rstrip(word_final_punctuation)
    code = None
    if len(token) > 2 and token[-2:] in star_list:
        token, code = token[:-2], token[-2:]
        token = token.rstrip(word_final_punctuation)
    token = keep_allowed_chars(token, allowed=set(["'", '-']))
    if keep_case and token.lower() not in cgn_utils.remove_words:
        return token, code
    return lowercase(token), code


def is_non_lexical(label):
    '''Whether a cleaned word label holds only CGN markers or filled pauses
    (ggg, xxx, uh, uhm, mmm, mm-hu, ...), with or without a star code.
    '''
    tokens = [t[:-2] if t[-2:] in cgn_utils.star_list else t
        for t in label.split()]
    return bool(tokens) and all(t in cgn_utils.remove_words for t in tokens)


def is_partial(label):
    '''Whether a cleaned word label is part of a split compound, marked by a
    leading or trailing dash (e.g. mond- in mond- en klauwzeer).
    '''
    return any(t.startswith('-') or t.endswith('-') for t in label.split())


word_final_punctuation = '.,;:!?'


def remove_unwanted_tokens(tokens, remove_words):
    '''Remove unwanted tokens from a list of tokens.
    '''
    output = []
    for token in tokens:
        tok = token.strip(string.punctuation)
        if tok.lower() in remove_words:
            continue
        output.append(token)
    return output


def normalize_unicode(text):
    '''Normalize unicode to NFKC.
    e.g. unicodedata.normalize("NFKC", "ﬁlm ①") -> "film 1"
    '''
    return unicodedata.normalize('NFKC', text)

def normalize_quotes_dashes(text):
    '''Normalize typographic quotes/dashes to plain ASCII.
    '''
    replacements = {'’': "'",'‘': "'",'“': '"','”': '"','–': '-','—': '-',}
    for src, tgt in replacements.items():
        text = text.replace(src, tgt)
    return text

def lowercase(text):
    'Lowercase text'
    return text.lower()

def normalize_question_and_exclamation_mark(text):
    '''Collapse repeated sentence-final punctuation to a single ? or !
    '''
    def repl(match):
        seq = match.group(0)
        return '?' if '?' in seq else '!'
    return re.sub(r'[?!]{2,}', repl, text)

def normalize_ellipsis_to_eol(text):
    "CGN: treat ellipsis (...) as an end-of-line marker"
    text = normalize_question_and_exclamation_mark(text)
    text = re.sub(r'\.{3,}', '.', text)     # '...' or longer -> newline
    text = re.sub(r'\s+([.?!])', r'\1', text)
    return text

def normalize_whitespace(text):
    '''Collapse spaces/tabs.
    ''' 
    return ' '.join(text.split())

def keep_allowed_chars(text, allowed = None):
    '''Keep only letters, digits, whitespace, and: ' , . ? ! -
    '''
    if allowed is None:
        allowed = set(["'", ",", ".", "?", "!", "-"])
    out = []
    for ch in text:
        if ch.isalpha() or ch.isdigit() or ch in allowed or ch.isspace():
            out.append(ch)
    return ''.join(out)

def remove_cgn_codes(token, star_list):
    '''Remove trailing CGN codes like *v even when followed by punctuation
    '''
    m = re.match(r"^(.*?)(\*[^ \t\r\n.,;:!?]+)?([.,;:!?]+)?$", token)
    if not m:
        return token

    base, code, punct = m.group(1), m.group(2), m.group(3)

    if code in star_list:
        return base + (punct or '')
    return token

def remove_cgn_codes_from_tokens(tokens, star_list = None):
    if star_list is None:
        star_list = cgn_utils.star_list
    'Apply CGN code removal to a list of tokens'
    return [remove_cgn_codes(tok, star_list) for tok in tokens]

def expand_clitic_tokens(tokens, clitic_map = None):
    '''Expand clitics in a list of tokens.
    '''
    if clitic_map is None:
        clitic_map = cgn_utils.cgn_clitic_map
    expanded = []
    for tok in tokens:
        if tok in clitic_map:
            expanded.extend(clitic_map[tok].split())
        else:
            expanded.append(tok)
    return expanded

def remove_non_word_dashes(text):
    '''Remove dashes not occurring inside words'''
    # remove dashes with whitespace on at least one side
    text = re.sub(r'\s+-\s+', ' ', text)   # " - " -> space
    text = re.sub(r'(^|\s)-(\s|$)', r'\1', text)  # leading/trailing dashes
    return text

def collapse_multiple_eols(text):
    '''map two or more sentence end markers (.) to a single one.
    '''
    def repl(match):
        seq = match.group(0)
        return '?' if '?' in seq else '!'
    return re.sub(r'[.?!]{2,}', repl, text)

test_sentences = [
    "  'k   weet   't   niet...   z'n   fiets*a  is  kapot!!??  ",
    "d’r  jas*d,  ja  —  die  heb  'k   gezien...  echt!!! ",
    "'tis   wel  mooi??!!   maar   m’n  huis*z   nee... ",
    "  ‘k   zag  'm   lopen*v,   en   d’rin  stond  iets?? ",
    "Da’s   raar . . .   ‘t   klopt*d  niet!!! ",
    "  z’n  broer*v  zei:   “nee!!”   maar  'k  denk  ??  anders ",
    "  m’n   auto*a kapot...  'k  ben  boos!!! ",
    "  d’r  hond*n   liep  weg . . .  ‘t   was  stil?? ",
    "ja   ...   nee   ?! ?!   'k   snap  't  echt  niet*d ",
    "  ‘t   is   klaar!!   z’n   idee*x  werkte  niet . . .  uhm",
    "dit  -  echt  -  werkt  niet!!! Xxx.",
    "-  nee  -  zo  bedoel  ik  het  niet",
    "co-op  is  iets  anders  dan  co op  -  echt! xxx.",
    "dit-is-goed  maar  dit  -  is  fout ggg",
]

def small_test():
    for sentence in test_sentences:
        print("Original: ", repr(sentence))
        cleaned = clean_dutch_cgn(sentence)
        print("Cleaned:  ", repr(cleaned))
        print()



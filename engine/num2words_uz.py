ONES = ['', 'бир', 'икки', 'уч', 'тўрт', 'беш', 'олти', 'етти', 'саккиз', 'тўққиз']
TEENS = ['ўн', 'ўн бир', 'ўн икки', 'ўн уч', 'ўн тўрт', 'ўн беш', 'ўн олти', 'ўн етти', 'ўн саккиз', 'ўн тўққиз']
TENS = ['', '', 'йигирма', 'ўттиз', 'қирқ', 'эллик', 'олтмиш', 'етмиш', 'саксон', 'тўқсон']


def three_digit_words(n):
    if n == 0:
        return ''
    words = []
    h, rem = divmod(n, 100)
    if h:
        words.append(ONES[h] + ' юз')
    if rem:
        if rem < 10:
            words.append(ONES[rem])
        elif rem < 20:
            words.append(TEENS[rem - 10])
        else:
            t, o = divmod(rem, 10)
            words.append(TENS[t])
            if o:
                words.append(ONES[o])
    return ' '.join(words)


def number_to_words_uz(n):
    """Convert an integer (so'm amount) to Uzbek Cyrillic words,
    in the style used in UzAuto/NEO INSURANCE documents:
    '<millions words> миллион <thousands words> минг <remainder words>'
    """
    n = int(n)
    if n == 0:
        return 'нол'
    billions, rem = divmod(n, 1_000_000_000)
    millions, rem = divmod(rem, 1_000_000)
    thousands, rem = divmod(rem, 1_000)
    parts = []
    if billions:
        parts.append(three_digit_words(billions) + ' миллиард')
    if millions:
        parts.append(three_digit_words(millions) + ' миллион')
    if thousands:
        parts.append(three_digit_words(thousands) + ' минг')
    if rem:
        parts.append(three_digit_words(rem))
    return ' '.join(parts)


def format_sum_uzs(n):
    """e.g. '115,640,000.00 \\n(бир юз ўн беш миллион олти юз қирқ минг сўм 00 тийин)Ўзбек сўми'"""
    n_int = int(round(n))
    words = number_to_words_uz(n_int)
    return f"{n_int:,}.00 \n({words} сўм 00 тийин)Ўзбек сўми"


if __name__ == '__main__':
    tests = [77_096_000, 2_160_000, 115_640_000, 3_237_920, 96_370_000]
    for t in tests:
        print(t, '->', number_to_words_uz(t))

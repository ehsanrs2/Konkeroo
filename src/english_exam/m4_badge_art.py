"""Original Adventure emblems: jewel enamel, metal bevels and playful motifs."""

ART_VERSION = "konkeroo-adventure-v1"

# Enamel light/dark, metal light/dark, and original foreground illustration.
_ART = {
    "first_step": (
        "#35DF91",
        "#07543D",
        "#FFF1A3",
        "#AD6315",
        (
            '<path d="M37 96V38" stroke="#FFE49A" stroke-width="6"/>'
            '<path d="M40 39Q57 30 80 43L80 70Q59 58 40 68Z" fill="#F7FAFF"/>'
            '<path d="M40 39l13-3v10l-13 3m13-3 13 1v11l-13-2m13-9 14 6v10l-14-5" '
            'fill="#24304E" stroke="none"/><path d="M27 98h28" stroke="#FFE49A"/>'
        ),
    ),
    "steady_learner": (
        "#BC7AFF",
        "#482086",
        "#FFEF9F",
        "#AC5B1D",
        (
            '<path d="M31 43h66v54H31z" fill="#FFF0D4"/>'
            '<path d="M31 43h66v16H31z" fill="#DD8DFF"/>'
            '<path d="M44 36v15m40-15v15" stroke="#FFDA70" stroke-width="7"/>'
            '<path d="M43 69h9m11 0h9m-29 12h9" stroke="#75618E"/>'
            '<path d="m63 82 10 10 20-25" stroke="#50E59A" stroke-width="8"/>'
        ),
    ),
    "review_ranger": (
        "#38C8FF",
        "#063B9D",
        "#BBF6FF",
        "#2364B5",
        (
            '<path d="M43 42h42v8H43zM43 94h42v8H43z" fill="#FFD171"/>'
            '<path d="M47 50Q47 67 64 72Q81 78 81 94H47Q47 78 64 72Q81 67 81 50Z" '
            'fill="#D9F9FF"/><path d="M51 58h26l-13 12zM51 90l13-13 13 13z" '
            'fill="#FFB843" stroke="none"/>'
        ),
    ),
    "comeback": (
        "#8AE752",
        "#12552D",
        "#FFF0A1",
        "#A96812",
        (
            '<path d="M42 57a25 25 0 0 1 43-7M86 46v16H70M86 80a25 25 0 0 1-43 7'
            'M42 91V75h16" fill="none" stroke="#FFD96F" stroke-width="9"/>'
        ),
    ),
    "word_explorer": (
        "#FFB03C",
        "#9E360E",
        "#FFF3BA",
        "#D06A1B",
        (
            '<circle cx="64" cy="72" r="29" fill="#FFD674"/>'
            '<circle cx="64" cy="72" r="23" fill="#154D9B"/>'
            '<path d="m79 52-9 25-21 15 9-25z" fill="#FFF0B0"/>'
            '<path d="m79 52-9 25-12-10z" fill="#FF7939"/>'
            '<path d="M64 49v6m0 34v6M41 72h6m34 0h6" stroke="#D7F3FF"/>'
        ),
    ),
    "memory_keeper": (
        "#8EADFF",
        "#292E77",
        "#D6E4FF",
        "#52668C",
        (
            '<ellipse cx="64" cy="72" rx="33" ry="14" transform="rotate(40 64 72)" '
            'fill="none" stroke="#D6F1FF"/><ellipse cx="64" cy="72" rx="33" ry="14" '
            'transform="rotate(-40 64 72)" fill="none" stroke="#D6F1FF"/>'
            '<circle cx="64" cy="72" r="9" fill="#D6F1FF"/>'
        ),
    ),
    "context_detective": (
        "#B6A9FF",
        "#35346D",
        "#DDE5FF",
        "#626E99",
        (
            '<path d="M31 49q16-7 33 4 17-11 33-4v42q-17-7-33 4-17-11-33-4z" '
            'fill="#E7EBFF"/><path d="M64 53v42M39 61h14m-14 10h14"/>'
            '<circle cx="81" cy="74" r="13" fill="#8EC8FF"/><path d="m91 84 11 13" '
            'stroke="#E7EBFF" stroke-width="8"/>'
        ),
    ),
    "exam_ready": (
        "#A4B5FF",
        "#35336F",
        "#E6E7FF",
        "#62638F",
        (
            '<path d="m26 55 38-17 38 17-38 17zM44 67v19q20 13 40 0V67" '
            'fill="#A8B9EF"/><path d="M96 58v25" stroke="#E6E7FF"/>'
            '<path d="M43 96h42" stroke="#E6E7FF" stroke-width="7"/>'
        ),
    ),
}


def badge_svg(rule_id: str) -> str:
    """Draw a self-contained hexagonal medallion; each ID is unique in the gallery."""
    light, dark, metal, shadow, motif = _ART[rule_id]
    key = rule_id.replace("_", "-")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 144" '
        'aria-hidden="true" focusable="false">'
        f'<defs><linearGradient id="{key}-metal" x2=".8" y2="1">'
        f'<stop stop-color="{metal}"/><stop offset=".32" stop-color="{shadow}"/>'
        f'<stop offset=".56" stop-color="{metal}"/><stop offset="1" stop-color="{shadow}"/>'
        f'</linearGradient><radialGradient id="{key}-gem" cx=".35" cy=".22" r=".9">'
        f'<stop stop-color="{light}"/><stop offset="1" stop-color="{dark}"/>'
        '</radialGradient></defs>'
        '<path d="M64 5 113 32 119 92 64 136 9 92 15 32Z" fill="#060D28"/>'
        f'<path d="M64 8 111 35 115 90 64 130 13 90 17 35Z" '
        f'fill="url(#{key}-metal)" stroke="{metal}" stroke-width="1.5"/>'
        f'<path d="M64 19 101 42 104 85 64 116 24 85 27 42Z" '
        f'fill="url(#{key}-gem)" stroke="{shadow}" stroke-width="4"/>'
        '<path d="M28 45 64 23 99 44 64 36Z" fill="#FFFFFF" opacity=".23"/>'
        '<path d="M26 82 64 113 102 83 64 99Z" fill="#06132F" opacity=".22"/>'
        f'<g stroke="#202640" stroke-width="2.4" stroke-linecap="round" '
        f'stroke-linejoin="round">{motif}</g>'
        f'<g fill="url(#{key}-metal)" stroke="{shadow}" stroke-width=".8">'
        '<path d="M35 119Q12 110 7 82Q24 92 29 107Q22 88 23 79Q37 91 37 112Z"/>'
        '<path d="M93 119Q116 110 121 82Q104 92 99 107Q106 88 105 79Q91 91 91 112Z"/>'
        '<path d="M64 113 77 124 64 139 51 124Z"/></g>'
        '<path d="m64 117 8 7-8 9-8-9z" fill="#FFF0B4"/>'
        '<path d="m22 27 2 6 6 2-6 2-2 6-2-6-6-2 6-2z" fill="#FFF7D6"/>'
        '</svg>'
    )


def mascot_svg() -> str:
    """Original friendly explorer mascot, decorative and independent of achievement state."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 160" '
        'aria-hidden="true" focusable="false">'
        '<defs><linearGradient id="roo-fur" x2=".8" y2="1">'
        '<stop stop-color="#FFDA82"/><stop offset="1" stop-color="#C86D27"/>'
        '</linearGradient><radialGradient id="roo-aura"><stop stop-color="#FFD873" '
        'stop-opacity=".65"/><stop offset="1" stop-color="#FFD873" stop-opacity="0"/>'
        '</radialGradient></defs><circle cx="132" cy="80" r="78" fill="url(#roo-aura)"/>'
        '<g stroke="#673819" stroke-width="2.6" stroke-linejoin="round">'
        '<path d="M112 125Q55 146 29 120Q15 107 7 110Q28 151 88 150L133 138Z" '
        'fill="url(#roo-fur)"/>'
        '<path d="M133 89Q171 77 179 110L166 139H139Z" fill="#31639D"/>'
        '<ellipse cx="125" cy="119" rx="33" ry="34" fill="url(#roo-fur)"/>'
        '<ellipse cx="129" cy="121" rx="19" ry="25" fill="#FFE2A0" stroke="none"/>'
        '<path d="M105 128Q76 131 68 149L122 149Q137 139 124 128Z" fill="#E9A64E"/>'
        '<path d="M145 107Q166 100 181 75L190 81Q186 111 157 125Z" fill="#F2AA55"/>'
        '<path d="M111 51Q84 7 97 4Q118 8 130 47Z" fill="url(#roo-fur)"/>'
        '<path d="M111 39Q97 13 101 12Q112 17 120 40Z" fill="#EF9277" stroke="none"/>'
        '<path d="M142 48Q147 7 166 4Q177 19 158 57Z" fill="url(#roo-fur)"/>'
        '<path d="M151 40Q155 17 164 13Q167 23 157 41Z" fill="#EF9277" stroke="none"/>'
        '<ellipse cx="132" cy="67" rx="34" ry="32" fill="url(#roo-fur)"/>'
        '<ellipse cx="153" cy="79" rx="24" ry="17" fill="#FFE4AE"/>'
        '<path d="M146 79Q157 92 169 79" fill="none" stroke-linecap="round"/>'
        '<ellipse cx="172" cy="74" rx="8" ry="5" fill="#483047"/>'
        '<ellipse cx="141" cy="62" rx="8" ry="11" fill="#FFFDF4"/>'
        '<ellipse cx="144" cy="64" rx="4.5" ry="7" fill="#263049" stroke="none"/>'
        '<circle cx="145" cy="61" r="2" fill="white" stroke="none"/>'
        '<path d="m94 44 31-19 42 13-34 20zM113 47v12q16 8 33-5V44" '
        'fill="#222B5B" stroke="#A38BDD"/>'
        '<path d="M165 38v17" stroke="#FFD164"/><circle cx="165" cy="58" r="3" '
        'fill="#FFD164" stroke="none"/>'
        '<path d="m188 44 6 13 15 2-11 10 3 14-13-7-13 7 3-14-11-10 15-2z" '
        'fill="#FFD557" stroke="#FFF2B0"/></g></svg>'
    )

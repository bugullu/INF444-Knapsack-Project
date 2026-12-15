"""Original isometric illustration of the classroom packing."""


from lab.i18n import tr


def packing_figure():
    def point(x, y, z=0):
        return 192 + 46*x - 34*y, 156 + 18*x + 19*y - z

    def polygon(vertices, color):
        coords = " ".join(f"{x},{y}" for x, y in vertices)
        return f'<polygon points="{coords}" fill="{color}" stroke="#081625" stroke-width="1.6"/>'

    def block(start, end, colors, label):
        a, b, c, d = [point(x, y, 54) for x, y in
                      [(start, 0), (end, 0), (end, 3), (start, 3)]]
        e, f, g = point(start, 3), point(end, 3), point(end, 0)
        x, y = point((start + end)/2, 1.5, 54)
        return (polygon([d, c, f, e], colors[1]) + polygon([b, c, f, g], colors[2])
                + polygon([a, b, c, d], colors[0])
                + f'<text transform="translate({x} {y+6}) skewY(21)" fill="#081625" '
                  f'font-size="25" font-weight="800" text-anchor="middle">{label}</text>')

    grid = ""
    for i in range(-6, 11):
        for a, b in ((point(i, -6), point(i, 10)), (point(-6, i), point(11, i))):
            grid += f'<path d="M{a[0]} {a[1]} L{b[0]} {b[1]}"/>'
    return f"""<svg viewBox="0 0 510 360" role="img" aria-label="{tr('Classroom example. Items one and two fill capacity five and give value eight.')}">
    <defs><radialGradient id="fade"><stop offset="35%" stop-color="white"/><stop offset="100%" stop-color="black"/></radialGradient>
    <mask id="gridmask"><rect width="510" height="360" fill="url(#fade)"/></mask></defs>
    <g mask="url(#gridmask)" stroke="#24405b" stroke-width="1">{grid}</g>
    {block(0, 2, ("#5eead4","#168d86","#126361"), "01")}
    {block(2, 5, ("#a6d5ff","#4b86cf","#2a5791"), "02")}
    <g fill="none" stroke="#8aa8c6" stroke-width="1.4"><path d="M185 134V59H66 M297 178V85H446 M80 231l230 90 m-233 -85l6 -10 m224 100l6 -10"/></g>
    <g fill="#f1f5f9" font-family="monospace" font-size="16"><text x="322" y="310" font-size="14" fill="#9cc0de">{tr('EXAMPLE · V = 8')}</text><text x="66" y="47">{tr('W 2 · V 3')}</text><text x="345" y="73">{tr('W 3 · V 5')}</text>
    <text transform="translate(119 267) rotate(21)" fill="#9cc0de">{tr('CAPACITY 5 / 5')}</text></g></svg>"""


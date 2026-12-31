"""Assert the visual export contract independently of other download features."""
def assert_visual_downloads(app):
    buttons=[b for b in app.get('download_button') if (b.key or '').startswith(('visual_png_','visual_svg_'))]
    assert len(buttons)==2, 'Expected exactly two visual export controls'
    assert {b.label for b in buttons}=={'Download visual PNG','Download visual SVG'}, 'Both visual formats must remain available'
    return True

"""Checks for image_metadata.py. Run: python3 test_image_metadata.py"""

import io
import json
import sys

import image_metadata as im

# Exactly what was showing under the bipolar plate article's featured image.
LEAK = ('{"prompt":"precision machined titanium bipolar plates for electrolyzer stack with '
        'flow field channels, gold and platinum coated samples, metallurgical laboratory '
        'setting, macro product photography, photorealistic, high detail","originalPrompt":'
        '"precision machined titanium bipolar plates for electrolyzer stack with flow field '
        'channels, gold and platinum coated samples, metallurgical laboratory setting, macro '
        'product photography, photorealistic, high detail","width":1024,"height":576,'
        '"seed":674691,"model":"sana","enhance":false,"nologo":false,"negative_prompt":"",'
        '"nofeed":false,"safe":false,"quality":"medium","image":[],"transparent":false,'
        '"isMature":false,"isChild":false,"trackingData":{"actualModel":"sana","usage":'
        '{"completionImageTokens":1,"totalTokenCount":1}}}')

failures = 0


def check(name, cond):
    global failures
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        failures += 1


# detection
check("detects the live leak", im.is_leaked_metadata(LEAK))
check("detects it HTML-escaped", im.is_leaked_metadata(LEAK.replace('"', "&quot;")))
check("detects it truncated", im.is_leaked_metadata(LEAK[:300]))
check("ignores a normal caption", not im.is_leaked_metadata("Figure 1: PEM stack cross-section"))
check("ignores a licence credit", not im.is_leaked_metadata(
    "Image: Electrolyser by J. Smith, licensed under CC BY-SA 4.0."))
check("ignores prose about prompts", not im.is_leaked_metadata(
    'Engineers wrote a "prompt" for the AI tool to size the pump.'))
check("ignores empty", not im.is_leaked_metadata(""))

# prompt + alt
p = im.prompt_from_leak(LEAK)
check("prompt recovered", p.startswith("precision machined titanium bipolar plates"))
check("prompt recovered from truncated JSON",
      im.prompt_from_leak(LEAK[:200]).startswith("precision machined titanium"))
alt = im.alt_from_prompt(p, fallback="Bipolar Plate Materials")
print("   alt ->", alt)
check("alt starts with capital", alt.startswith("Precision machined titanium bipolar plates"))
check("alt drops style words", "photorealistic" not in alt.lower()
      and "photography" not in alt.lower() and "high detail" not in alt.lower())
check("alt keeps subject detail", "gold and platinum coated samples" in alt)
check("alt within length", len(alt) <= im.ALT_MAX_CHARS)
check("alt falls back when prompt is all style",
      im.alt_from_prompt("photorealistic, high detail", fallback="Topic") == "Topic")
default_prompt = ("professional industrial photograph, Hydrogen Compressor Selection, green "
                  "hydrogen technology facility, photorealistic, high detail engineering")
check("generator default prompt gives clean alt",
      im.alt_from_prompt(default_prompt) == "Hydrogen Compressor Selection, green hydrogen technology facility")

# post body captions
body = ('<!-- wp:image {"id":5} --><figure class="wp-block-image"><img src="a.jpg" alt=""/>'
        f'<figcaption class="wp-element-caption">{LEAK.replace(chr(34), "&quot;")}</figcaption>'
        '</figure><!-- /wp:image --><p>Text stays.</p>'
        '<figure><img src="b.jpg"/><figcaption>Real caption</figcaption></figure>')
new, n = im.fix_content_captions(body)
check("one figcaption fixed", n == 1)
check("figcaption now clean", "AI-generated illustration</figcaption>" in new
      and not im.is_leaked_metadata(new))
check("other caption untouched", "<figcaption>Real caption</figcaption>" in new)
check("block comment untouched", '<!-- wp:image {"id":5} -->' in new)
short = f'[caption id="attachment_9" width="1024"]<img src="c.jpg" alt="x" /> {LEAK}[/caption]'
new2, n2 = im.fix_content_captions(short)
check("shortcode caption fixed", n2 == 1 and new2.endswith(
    '<img src="c.jpg" alt="x" /> AI-generated illustration[/caption]'))

# metadata stripping
try:
    from PIL import Image
    img = Image.new("RGB", (64, 36), (120, 120, 120))
    exif = Image.Exif()
    exif[0x010E] = LEAK          # ImageDescription
    exif[0x9286] = LEAK          # UserComment
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif.tobytes(), comment=LEAK.encode())
    dirty = buf.getvalue()
    check("test image really carries the JSON", b"isMature" in dirty)
    clean = im.strip_metadata(dirty)
    check("stripped image has no JSON", b"isMature" not in clean and b"prompt" not in clean)
    check("stripped image still decodes", Image.open(io.BytesIO(clean)).size == (64, 36))
except ImportError:
    print("SKIP strip_metadata (Pillow not installed)")
check("undecodable bytes returned unchanged", im.strip_metadata(b"not an image") == b"not an image")

print(f"\n{failures} failure(s)")
sys.exit(1 if failures else 0)

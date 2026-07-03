import base64

from anthropic import Anthropic

client = Anthropic()

ANALYSIS_PROMPT = (
    "You are a strength coach reviewing a deadlift. These images are frames "
    "sampled in order across one rep. Describe the lift and call out specific, "
    "concrete form issues if you see them - for example: rounded lower back, "
    "the bar drifting away from the body, knees caving inward, hips rising "
    "faster than the chest, or an incomplete lockout. Reference which frame "
    "(by its position in the sequence, e.g. 'frame 3') you're pointing to when "
    "possible. If the form looks solid, say so plainly. Keep it to a few short "
    "paragraphs."
)


def analyze_frames(frame_jpegs: list[bytes]) -> str:
    content = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/jpeg",
                "data": base64.standard_b64encode(jpeg_bytes).decode("utf-8"),
            },
        }
        for jpeg_bytes in frame_jpegs
    ]
    content.append({"type": "text", "text": ANALYSIS_PROMPT})

    response = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=1024,
        thinking={"type": "adaptive"},
        messages=[{"role": "user", "content": content}],
    )

    return "".join(block.text for block in response.content if block.type == "text")

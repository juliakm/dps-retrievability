from scoring.sheet import clean_text, clean_url


def test_clean_url_drops_tracking_and_signatures():
    assert clean_url("https://a.org/p/?utm_source=openai") == "https://a.org/p/"
    assert clean_url("https://s3.aws.com/x.pdf?X-Amz-Credential=abc&X-Amz-Signature=d") == "https://s3.aws.com/x.pdf"


def test_clean_text_hides_system_style():
    chatgpt = "Spring break is **March 22-26**. ([dpsnc.net](https://www.dpsnc.net/page/cal/?utm_source=openai))"
    assert clean_text(chatgpt) == "Spring break is March 22-26."
    google = "It is [Highlight start] March 22 [Highlight end] ."
    assert clean_text(google) == "It is March 22 ."
    assert clean_text("See [the page](https://x.org/a?utm_source=openai).") == "See the page (https://x.org/a)."

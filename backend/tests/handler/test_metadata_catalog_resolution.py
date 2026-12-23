import pytest

from handler.metadata_catalog.resolution import resolve_description, resolve_value

UI_LOCALES = (
    "bg-BG",
    "cs-CZ",
    "de-DE",
    "en-GB",
    "en-US",
    "es-ES",
    "fr-FR",
    "hu-HU",
    "it-IT",
    "ja-JP",
    "ko-KR",
    "pl-PL",
    "pt-BR",
    "ro-RO",
    "ru-RU",
    "tr-TR",
    "zh-CN",
    "zh-TW",
)


@pytest.mark.parametrize("locale", UI_LOCALES)
def test_supported_ui_locales_keep_the_source_priority_contract(locale: str) -> None:
    """Each supported UI locale resolves a deterministic accepted source."""
    resolved = resolve_description(
        requested_locale=locale,
        local_texts={"en": "Manual English"},
        catalog_texts={locale: f"Catalog {locale}"},
        provider_texts={locale: f"Provider {locale}"},
        catalog_revision=7,
    )

    expected_text = (
        "Manual English" if locale.startswith("en-") else f"Catalog {locale}"
    )
    expected_source = "manual" if locale.startswith("en-") else "catalog"
    expected_revision = None if locale.startswith("en-") else 7

    assert resolved.text == expected_text
    assert resolved.requested_locale == locale
    assert resolved.resolved_locale == ("en" if locale.startswith("en-") else locale)
    assert resolved.source == expected_source
    assert resolved.catalog_revision == expected_revision


def test_manual_exact_wins_and_english_fallback_keeps_source_priority() -> None:
    exact = resolve_description(
        requested_locale="de-DE",
        local_texts={"de-DE": "Private German", "en": "Manual English"},
        catalog_texts={"de-DE": "Catalog German", "en": "Catalog English"},
        provider_texts={"de-DE": "Provider German"},
        catalog_revision=3,
    )
    fallback = resolve_description(
        requested_locale="it-IT",
        local_texts={"en-GB": "Manual English"},
        catalog_texts={"en": "Catalog English"},
        provider_texts={"en": "Provider English"},
        catalog_revision=3,
    )

    assert (exact.text, exact.source, exact.catalog_revision) == (
        "Private German",
        "manual",
        None,
    )
    assert (fallback.text, fallback.resolved_locale, fallback.source) == (
        "Manual English",
        "en-GB",
        "manual",
    )


def test_chinese_regions_do_not_cross_fallback_between_catalog_texts() -> None:
    resolved = resolve_description(
        requested_locale="zh-TW",
        local_texts=None,
        catalog_texts={"zh-CN": "Simplified catalog text"},
        provider_texts={"zh-TW": "Traditional provider text"},
        catalog_revision=9,
    )

    assert (resolved.text, resolved.resolved_locale, resolved.source) == (
        "Traditional provider text",
        "zh-TW",
        "provider",
    )


def test_explicit_local_value_can_hide_catalog_value() -> None:
    assert (
        resolve_value(
            local_is_explicit=True,
            local_value=None,
            catalog_value="Catalog title",
            provider_value="Provider title",
            derived_value="Derived title",
        )
        is None
    )
    assert (
        resolve_value(
            local_is_explicit=False,
            local_value=None,
            catalog_value=None,
            provider_value="Provider title",
            derived_value="Derived title",
        )
        == "Provider title"
    )

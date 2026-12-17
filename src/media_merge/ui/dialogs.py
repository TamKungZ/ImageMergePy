import html

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..constants import APP_FALLBACK_TITLE, IMAGE_EXTS, LANGUAGE_NATIVE_NAMES, VIDEO_EXTS
from ..metadata import APP_DIR, APP_METADATA
from . import theme
from .widgets import Button, IconWidget, SmoothScrollArea, styled

_ABOUT_TEMPLATE = """\
<div style="line-height:1.45;">
  <h2 style="margin:0 0 6px 0;">{app_name}</h2>
  <p style="margin:0 0 12px 0; color:{muted};">{app_desc}</p>

  <table style="margin:0 0 12px 0;" cellpadding="2" cellspacing="0">
    <tr><td><b>{version_label}:</b></td><td>{version}</td></tr>
    <tr><td><b>{developer_label}:</b></td><td>{company}</td></tr>
    <tr><td><b>{license_label}:</b></td><td>{license_note}</td></tr>
  </table>

  <b>{features_label}</b>
  <ul style="margin:6px 0 12px 18px; padding:0;">
    <li>{feature_merge}</li>
    <li>{feature_deduplicate}</li>
    <li>{feature_order}</li>
    <li>{feature_rename}</li>
  </ul>

  <p style="margin:0 0 6px 0;"><b>{modes_label}:</b> {modes}</p>
  <p style="margin:0 0 6px 0;"><b>{images_label}:</b> {images}</p>
  <p style="margin:0 0 6px 0;"><b>{videos_label}:</b> {videos}</p>
  <p style="margin:0;"><b>{langs_label}:</b> {langs}</p>
</div>
"""


def build_about_html(t, lang_codes) -> str:
    modes = " | ".join(
        t(key)
        for key in ("mode_copy_keep", "mode_copy_delete", "mode_move", "mode_main_folder", "mode_inside_folder")
    )
    return _ABOUT_TEMPLATE.format(
        app_name=html.escape(APP_METADATA.get("app_name") or APP_FALLBACK_TITLE),
        app_desc=t("app_desc"),
        muted=theme.current().text2,
        version_label=t("about_version"),
        version=html.escape(APP_METADATA.get("product_version") or APP_METADATA.get("file_version") or "-"),
        developer_label=t("about_developer"),
        company=html.escape(APP_METADATA.get("company_name") or "-"),
        license_label=t("about_license"),
        license_note=html.escape(APP_METADATA.get("copyright") or "MIT License"),
        features_label=t("about_features"),
        feature_merge=t("about_feature_merge"),
        feature_deduplicate=t("about_feature_deduplicate"),
        feature_order=t("about_feature_order"),
        feature_rename=t("about_feature_rename"),
        modes_label=t("about_operation_modes"),
        modes=modes,
        images_label=t("about_supported_images"),
        images=", ".join(sorted(IMAGE_EXTS)),
        videos_label=t("about_supported_videos"),
        videos=", ".join(sorted(VIDEO_EXTS)),
        langs_label=t("about_languages"),
        langs=", ".join(LANGUAGE_NATIVE_NAMES.get(code, code.upper()) for code in lang_codes),
    )


def show_terms_dialog(parent, t) -> None:
    dialog = QDialog(parent)
    dialog.setModal(True)
    dialog.setWindowTitle(t("about_terms"))
    dialog.setMinimumSize(640, 520)
    dialog.resize(760, 620)

    root = QVBoxLayout(dialog)
    root.setContentsMargins(18, 18, 18, 12)
    root.setSpacing(12)

    content = QTextEdit(dialog)
    content.setReadOnly(True)
    content.setFrameShape(QFrame.NoFrame)
    content.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    content.setObjectName("termsText")
    terms_path = APP_DIR / "Terms_and_Policy.md"
    try:
        terms_text = terms_path.read_text(encoding="utf-8")
    except OSError:
        terms_text = "# Terms of Use and Privacy Policy\n\nDocument could not be loaded."
    content.setMarkdown(terms_text)
    root.addWidget(content, 1)

    buttons = QHBoxLayout()
    buttons.addStretch(1)
    close_button = Button("accent", parent=dialog)
    close_button.setText(t("about_ok"))
    close_button.setFixedWidth(104)
    close_button.clicked.connect(dialog.accept)
    buttons.addWidget(close_button)
    root.addLayout(buttons)

    dialog.exec()


def show_about_dialog(parent, t, lang_codes) -> None:
    dialog = QDialog(parent)
    dialog.setModal(True)
    dialog.setWindowTitle(t("app_title") or APP_FALLBACK_TITLE)
    dialog.setMinimumSize(640, 520)
    dialog.resize(760, 620)

    root = QVBoxLayout(dialog)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)

    body = styled(QWidget(), "aboutBody")
    body_layout = QVBoxLayout(body)
    body_layout.setContentsMargins(24, 22, 24, 18)
    body_layout.setSpacing(14)

    header = QHBoxLayout()
    header.setContentsMargins(0, 0, 0, 0)
    header.setSpacing(14)

    app_icon = QLabel(body)
    app_icon.setFixedSize(64, 64)
    icon_path = APP_DIR / (APP_METADATA.get("icon_png") or "assets/icons/app-icon-256.png")
    pixmap = QPixmap(str(icon_path))
    if not pixmap.isNull():
        app_icon.setPixmap(pixmap.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
    else:
        app_icon.setObjectName("aboutIconFallback")
        app_icon.setText("IM")
        app_icon.setAlignment(Qt.AlignCenter)
    header.addWidget(app_icon)

    titles = QVBoxLayout()
    titles.setContentsMargins(0, 2, 0, 0)
    titles.setSpacing(3)
    app_name = QLabel(APP_METADATA.get("app_name") or APP_FALLBACK_TITLE, body)
    app_name.setObjectName("aboutTitle")
    app_desc = QLabel(t("app_desc"), body)
    app_desc.setObjectName("aboutDescription")
    app_desc.setWordWrap(True)
    titles.addWidget(app_name)
    titles.addWidget(app_desc)
    titles.addStretch(1)
    header.addLayout(titles, 1)
    body_layout.addLayout(header)

    meta = styled(QFrame(), "aboutCard")
    meta_layout = QGridLayout(meta)
    meta_layout.setContentsMargins(16, 12, 16, 12)
    meta_layout.setHorizontalSpacing(18)
    meta_layout.setVerticalSpacing(8)
    meta_layout.setColumnStretch(1, 1)
    meta_layout.setColumnStretch(3, 1)

    meta_items = (
        (0, 0, t("about_version"), APP_METADATA.get("product_version") or APP_METADATA.get("file_version") or "-"),
        (0, 2, t("about_developer"), APP_METADATA.get("company_name") or "-"),
        (1, 0, t("about_license"), APP_METADATA.get("copyright") or "MIT License"),
    )
    for row, column, label_text, value_text in meta_items:
        label = QLabel(label_text, meta)
        label.setObjectName("aboutMetaLabel")
        value = QLabel(value_text, meta)
        value.setObjectName("aboutMetaValue")
        value.setWordWrap(True)
        meta_layout.addWidget(label, row, column)
        meta_layout.addWidget(value, row, column + 1)
    body_layout.addWidget(meta)

    features_title = QLabel(t("about_features"), body)
    features_title.setObjectName("aboutSectionTitle")
    body_layout.addWidget(features_title)

    features = styled(QFrame(), "aboutCard")
    features_layout = QGridLayout(features)
    features_layout.setContentsMargins(10, 10, 10, 10)
    features_layout.setHorizontalSpacing(8)
    features_layout.setVerticalSpacing(8)
    feature_items = (
        ("merge", t("about_feature_merge")),
        ("shield", t("about_feature_deduplicate")),
        ("sort", t("about_feature_order")),
        ("copy", t("about_feature_rename")),
    )
    for index, (icon_name, text) in enumerate(feature_items):
        card = styled(QFrame(), "aboutFeature")
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(10, 10, 10, 10)
        card_layout.setSpacing(9)
        card_layout.addWidget(IconWidget(icon_name, 18, "accent"))
        feature_label = QLabel(text, card)
        feature_label.setObjectName("aboutFeatureText")
        feature_label.setWordWrap(True)
        card_layout.addWidget(feature_label, 1)
        features_layout.addWidget(card, index // 2, index % 2)
    body_layout.addWidget(features)

    details = QVBoxLayout()
    details.setSpacing(6)
    details_items = (
        (t("about_operation_modes"), " | ".join(
            t(key)
            for key in ("mode_copy_keep", "mode_copy_delete", "mode_move", "mode_main_folder", "mode_inside_folder")
        )),
        (t("about_supported_images"), ", ".join(sorted(IMAGE_EXTS))),
        (t("about_supported_videos"), ", ".join(sorted(VIDEO_EXTS))),
        (t("about_languages"), ", ".join(LANGUAGE_NATIVE_NAMES.get(code, code.upper()) for code in lang_codes)),
    )
    for label_text, value_text in details_items:
        row = QHBoxLayout()
        row.setSpacing(8)
        label = QLabel(label_text, body)
        label.setObjectName("aboutDetailLabel")
        label.setFixedWidth(150)
        value = QLabel(value_text, body)
        value.setObjectName("aboutDetailValue")
        value.setWordWrap(True)
        value.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        row.addWidget(label)
        row.addWidget(value, 1)
        details.addLayout(row)
    body_layout.addLayout(details)
    body_layout.addStretch(1)

    scroll = SmoothScrollArea(dialog)
    scroll.setObjectName("aboutScroll")
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    scroll.setWidget(body)
    root.addWidget(scroll, 1)

    footer = styled(QWidget(), "aboutFooter")
    footer_layout = QHBoxLayout(footer)
    footer_layout.setContentsMargins(24, 10, 24, 12)
    terms_button = Button("standard", parent=dialog)
    terms_button.setText(t("about_terms"))
    terms_button.clicked.connect(lambda: show_terms_dialog(dialog, t))
    footer_layout.addWidget(terms_button)
    footer_layout.addStretch(1)
    ok_button = Button("accent", parent=dialog)
    ok_button.setText(t("about_ok"))
    ok_button.setFixedWidth(104)
    ok_button.clicked.connect(dialog.accept)
    footer_layout.addWidget(ok_button)
    root.addWidget(footer)

    dialog.exec()

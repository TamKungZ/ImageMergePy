from . import theme


def global_stylesheet(font_family: str, p: theme.Palette | None = None) -> str:
    p = p or theme.current()
    ff = font_family
    return f"""
    * {{ font-family: "{ff}"; }}
    QMainWindow, QWidget#central, QDialog, QMessageBox {{ background: {p.bg}; }}
    QLabel {{ color: {p.text}; }}
    QToolTip {{
        background: {p.card}; color: {p.text}; border: 1px solid {p.control_border};
        border-radius: 4px; padding: 4px 8px; font-size: 13px;
    }}

    /* ---------- navigation ---------- */
    QWidget#sidebar {{ background: {p.bg}; }}
    QLabel#brandName {{ color: {p.text}; font-size: 15px; font-weight: 600; }}

    /* ---------- page ---------- */
    QScrollArea#pageScroll {{ background: {p.bg}; border: none; }}
    QWidget#pageBody {{ background: {p.bg}; }}
    QLabel#pageTitle {{ color: {p.text}; font-size: 28px; font-weight: 600; }}
    QLabel#pageDesc {{ color: {p.text2}; font-size: 14px; }}
    QLabel#sectionLabel {{ color: {p.text}; font-size: 14px; font-weight: 600; padding-top: 10px; }}
    QLabel#hint {{ color: {p.text2}; font-size: 12px; }}
    QLabel#cardTitle {{ color: {p.text}; font-size: 14px; }}
    QLabel#cardDesc {{ color: {p.text2}; font-size: 12px; }}
    QWidget#aboutBody, QWidget#aboutFooter {{ background: {p.bg}; }}
    QScrollArea#aboutScroll {{ background: {p.bg}; border: none; }}
    QLabel#aboutIconFallback {{
        background: {p.accent}; color: {p.on_accent}; border-radius: 14px;
        font-size: 22px; font-weight: 700;
    }}
    QLabel#aboutTitle {{ color: {p.text}; font-size: 27px; font-weight: 700; }}
    QLabel#aboutDescription {{ color: {p.text2}; font-size: 14px; }}
    QFrame#aboutCard {{
        background: {p.card}; border: 1px solid {p.card_border}; border-radius: 8px;
    }}
    QLabel#aboutMetaLabel {{ color: {p.text2}; font-size: 12px; }}
    QLabel#aboutMetaValue {{ color: {p.text}; font-size: 13px; font-weight: 600; }}
    QLabel#aboutSectionTitle {{ color: {p.text}; font-size: 14px; font-weight: 700; padding-top: 2px; }}
    QFrame#aboutFeature {{
        background: {p.control}; border: 1px solid {p.control_border}; border-radius: 6px;
    }}
    QLabel#aboutFeatureText {{ color: {p.text}; font-size: 13px; }}
    QLabel#aboutDetailLabel {{ color: {p.text2}; font-size: 12px; }}
    QLabel#aboutDetailValue {{ color: {p.text}; font-size: 12px; }}
    QWidget#aboutFooter {{ border-top: 1px solid {p.divider}; }}
    QTextEdit#termsText {{
        background: {p.card}; color: {p.text}; border: 1px solid {p.card_border};
        border-radius: 8px; padding: 14px; font-size: 13px;
    }}
    QLabel#cardTitle:disabled, QLabel#cardDesc:disabled {{ color: {p.text_disabled}; }}
    QLabel#rowPath {{ color: {p.text}; font-size: 14px; }}
    QLabel#dropText {{ color: {p.text2}; font-size: 14px; }}
    QLabel#infoText {{ color: {p.text}; font-size: 14px; }}

    QFrame#sourcePanel {{ background: {p.card}; border: 1px solid {p.card_border}; border-radius: 4px; }}
    QFrame#sourcePanel[dragOver="true"] {{ border: 1px solid {p.accent}; }}
    QFrame#divider {{ background: {p.divider}; border: none; }}
    QScrollArea#listScroll {{ background: transparent; border: none; }}
    QWidget#listBody {{ background: transparent; }}

    QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {p.scroll_handle}; border-radius: 3px; min-height: 32px; margin: 0 3px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}

    /* ---------- controls ---------- */
    QComboBox#cardCombo {{
        background: {p.control}; color: {p.text}; border: 1px solid {p.control_border};
        border-bottom-color: {p.control_border_bottom}; border-radius: 4px;
        padding: 5px 30px 5px 12px; font-size: 14px;
    }}
    QComboBox#cardCombo:hover {{ background: {p.control_hover}; }}
    QComboBox#cardCombo::drop-down {{ border: none; width: 0; }}

    QMenu {{
        background: {p.card}; color: {p.text}; border: 1px solid {p.control_border};
        border-radius: 8px; padding: 4px; font-size: 14px;
    }}
    QMenu::item {{ padding: 7px 14px 7px 12px; margin: 1px 2px; border-radius: 4px; }}
    QMenu::item:selected {{ background: {p.nav_hover}; color: {p.text}; }}
    QMenu::indicator {{ width: 14px; height: 14px; margin-left: 4px; }}

    QLineEdit {{
        background: {p.control}; color: {p.text}; border: 1px solid {p.control_border};
        border-bottom-color: {p.control_strong}; border-radius: 4px; padding: 5px 10px; font-size: 14px;
        selection-background-color: {p.accent}; selection-color: {p.on_accent};
    }}
    QLineEdit:focus {{ border-bottom: 2px solid {p.accent}; }}

    QDialog QPushButton {{
        background: {p.control}; color: {p.text}; border: 1px solid {p.control_border};
        border-bottom-color: {p.control_border_bottom}; border-radius: 4px;
        padding: 5px 14px; font-size: 14px; min-width: 64px;
    }}
    QDialog QPushButton:hover {{ background: {p.control_hover}; }}
    QDialog QPushButton:pressed {{ background: {p.control_pressed}; }}
    QDialog QPushButton:default {{ background: {p.accent}; color: {p.on_accent}; border-color: {p.accent}; font-weight: 600; }}
    QDialog QPushButton:default:hover {{ background: {p.accent_hover}; border-color: {p.accent_hover}; }}
    QDialog QTextEdit {{
        background: {p.card}; color: {p.text}; border: 1px solid {p.card_border}; border-radius: 4px; padding: 8px;
    }}

    /* ---------- command bar + log ---------- */
    QWidget#actionBar {{ background: {p.bg}; border-top: 1px solid {p.divider}; }}
    QLabel#statusText {{ color: {p.text}; font-size: 14px; }}
    QLabel#statusText[kind="success"] {{ color: {p.success}; }}
    QLabel#statusText[kind="warning"] {{ color: {p.warning}; }}
    QLabel#statusText[kind="error"] {{ color: {p.danger}; }}
    QWidget#statChip {{ background: {p.card}; border: 1px solid {p.card_border}; border-radius: 4px; }}
    QLabel#chipLabel {{ color: {p.text2}; font-size: 12px; }}
    QLabel#chipValue {{ color: {p.text}; font-size: 13px; font-weight: 600; }}
    QLabel#chipValue[tone="success"] {{ color: {p.success}; }}
    QLabel#chipValue[tone="warning"] {{ color: {p.warning}; }}
    QLabel#chipValue[tone="danger"] {{ color: {p.danger}; }}
    QProgressBar {{ background: {p.divider}; border: none; }}
    QProgressBar::chunk {{ background: {p.accent}; border-radius: 1px; }}
    QFrame#logPanel {{ background: {p.log_bg}; border-radius: 8px; }}
    QLabel#logTitle {{ color: {p.log_muted}; font-size: 12px; font-weight: 600; }}
    QPushButton#logClearBtn {{
        background: transparent; color: {p.log_text}; border: none; border-radius: 4px;
        padding: 3px 8px; font-size: 12px;
    }}
    QPushButton#logClearBtn:hover {{ background: {p.log_hover}; }}
    QTextEdit#logText {{
        background: transparent; color: {p.log_text}; border: none; padding: 2px 14px 10px 14px; font-size: 12px;
        font-family: "Cascadia Mono", "Cascadia Code", "JetBrains Mono", "Consolas", "Courier New", monospace;
    }}
    """

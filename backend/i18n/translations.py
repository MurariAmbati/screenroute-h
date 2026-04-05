# made by murari ambati
"""Multi-language internationalization support for ScreenRoute."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Language(str, Enum):
    EN = "en"
    ES = "es"
    FR = "fr"
    DE = "de"
    ZH = "zh"
    JA = "ja"
    KO = "ko"
    AR = "ar"
    PT = "pt"
    HI = "hi"


class TextDirection(str, Enum):
    LTR = "ltr"
    RTL = "rtl"


LANGUAGE_CONFIG: dict[Language, dict[str, Any]] = {
    Language.EN: {"name": "English", "native_name": "English", "direction": TextDirection.LTR},
    Language.ES: {"name": "Spanish", "native_name": "Español", "direction": TextDirection.LTR},
    Language.FR: {"name": "French", "native_name": "Français", "direction": TextDirection.LTR},
    Language.DE: {"name": "German", "native_name": "Deutsch", "direction": TextDirection.LTR},
    Language.ZH: {"name": "Chinese", "native_name": "中文", "direction": TextDirection.LTR},
    Language.JA: {"name": "Japanese", "native_name": "日本語", "direction": TextDirection.LTR},
    Language.KO: {"name": "Korean", "native_name": "한국어", "direction": TextDirection.LTR},
    Language.AR: {"name": "Arabic", "native_name": "العربية", "direction": TextDirection.RTL},
    Language.PT: {"name": "Portuguese", "native_name": "Português", "direction": TextDirection.LTR},
    Language.HI: {"name": "Hindi", "native_name": "हिन्दी", "direction": TextDirection.LTR},
}


@dataclass
class TranslationBundle:
    language: Language
    namespace: str
    translations: dict[str, str] = field(default_factory=dict)


# Core UI translations
TRANSLATIONS: dict[Language, dict[str, str]] = {
    Language.EN: {
        "app.title": "ScreenRoute — Breast Cancer Screening Simulator",
        "nav.dashboard": "Dashboard",
        "nav.patients": "Patients",
        "nav.screening": "Screening",
        "nav.simulation": "Simulation",
        "nav.equity": "Health Equity",
        "nav.reports": "Reports",
        "nav.settings": "Settings",
        "risk.low": "Low Risk",
        "risk.moderate": "Moderate Risk",
        "risk.high": "High Risk",
        "risk.very_high": "Very High Risk",
        "risk.5year": "5-Year Risk",
        "risk.lifetime": "Lifetime Risk",
        "screening.mammography": "Mammography",
        "screening.mri": "Breast MRI",
        "screening.ultrasound": "Ultrasound",
        "screening.due": "Screening Due",
        "screening.overdue": "Overdue",
        "screening.scheduled": "Scheduled",
        "density.a": "Almost entirely fatty",
        "density.b": "Scattered fibroglandular densities",
        "density.c": "Heterogeneously dense",
        "density.d": "Extremely dense",
        "birads.0": "Incomplete — Need Additional Imaging",
        "birads.1": "Negative",
        "birads.2": "Benign",
        "birads.3": "Probably Benign",
        "birads.4": "Suspicious",
        "birads.5": "Highly Suggestive of Malignancy",
        "birads.6": "Known Biopsy-Proven Malignancy",
        "decision.title": "Shared Decision-Making",
        "decision.values": "Your Values",
        "decision.options": "Compare Options",
        "decision.confirm": "Confirm Decision",
        "consent.title": "Data Use Consent",
        "consent.clinical": "Clinical Care",
        "consent.research": "Research Use",
        "consent.ai": "AI-Powered Analysis",
        "consent.genomic": "Genomic Data",
        "equity.disparity": "Disparity Detected",
        "equity.gap": "Screening Gap",
        "report.generate": "Generate Report",
        "report.download": "Download",
        "common.save": "Save",
        "common.cancel": "Cancel",
        "common.submit": "Submit",
        "common.loading": "Loading...",
        "common.error": "An error occurred",
        "common.success": "Success",
    },
    Language.ES: {
        "app.title": "ScreenRoute — Simulador de Detección de Cáncer de Mama",
        "nav.dashboard": "Panel de Control",
        "nav.patients": "Pacientes",
        "nav.screening": "Detección",
        "nav.simulation": "Simulación",
        "nav.equity": "Equidad en Salud",
        "nav.reports": "Informes",
        "nav.settings": "Configuración",
        "risk.low": "Riesgo Bajo",
        "risk.moderate": "Riesgo Moderado",
        "risk.high": "Riesgo Alto",
        "risk.very_high": "Riesgo Muy Alto",
        "risk.5year": "Riesgo a 5 Años",
        "risk.lifetime": "Riesgo de por Vida",
        "screening.mammography": "Mamografía",
        "screening.mri": "Resonancia Magnética Mamaria",
        "screening.ultrasound": "Ultrasonido",
        "screening.due": "Detección Pendiente",
        "screening.overdue": "Atrasada",
        "screening.scheduled": "Programada",
        "decision.title": "Toma de Decisiones Compartida",
        "consent.title": "Consentimiento de Uso de Datos",
        "equity.disparity": "Disparidad Detectada",
        "report.generate": "Generar Informe",
        "common.save": "Guardar",
        "common.cancel": "Cancelar",
        "common.submit": "Enviar",
        "common.loading": "Cargando...",
        "common.error": "Ocurrió un error",
        "common.success": "Éxito",
    },
    Language.FR: {
        "app.title": "ScreenRoute — Simulateur de Dépistage du Cancer du Sein",
        "nav.dashboard": "Tableau de Bord",
        "nav.patients": "Patients",
        "nav.screening": "Dépistage",
        "nav.simulation": "Simulation",
        "nav.equity": "Équité en Santé",
        "nav.reports": "Rapports",
        "nav.settings": "Paramètres",
        "risk.low": "Risque Faible",
        "risk.moderate": "Risque Modéré",
        "risk.high": "Risque Élevé",
        "risk.very_high": "Risque Très Élevé",
        "screening.mammography": "Mammographie",
        "screening.mri": "IRM Mammaire",
        "decision.title": "Prise de Décision Partagée",
        "consent.title": "Consentement d'Utilisation des Données",
        "report.generate": "Générer le Rapport",
        "common.save": "Enregistrer",
        "common.cancel": "Annuler",
        "common.submit": "Soumettre",
        "common.loading": "Chargement...",
        "common.error": "Une erreur s'est produite",
        "common.success": "Succès",
    },
    Language.ZH: {
        "app.title": "ScreenRoute — 乳腺癌筛查模拟器",
        "nav.dashboard": "仪表板",
        "nav.patients": "患者",
        "nav.screening": "筛查",
        "nav.simulation": "模拟",
        "nav.equity": "健康公平",
        "nav.reports": "报告",
        "nav.settings": "设置",
        "risk.low": "低风险",
        "risk.moderate": "中等风险",
        "risk.high": "高风险",
        "risk.very_high": "极高风险",
        "screening.mammography": "乳腺X线检查",
        "screening.mri": "乳腺MRI",
        "decision.title": "共同决策",
        "consent.title": "数据使用同意",
        "report.generate": "生成报告",
        "common.save": "保存",
        "common.cancel": "取消",
        "common.submit": "提交",
        "common.loading": "加载中...",
        "common.error": "发生错误",
        "common.success": "成功",
    },
    Language.AR: {
        "app.title": "ScreenRoute — محاكي فحص سرطان الثدي",
        "nav.dashboard": "لوحة القيادة",
        "nav.patients": "المرضى",
        "nav.screening": "الفحص",
        "nav.simulation": "المحاكاة",
        "nav.equity": "العدالة الصحية",
        "nav.reports": "التقارير",
        "nav.settings": "الإعدادات",
        "risk.low": "خطر منخفض",
        "risk.moderate": "خطر متوسط",
        "risk.high": "خطر مرتفع",
        "risk.very_high": "خطر مرتفع جداً",
        "screening.mammography": "تصوير الثدي الشعاعي",
        "screening.mri": "التصوير بالرنين المغناطيسي",
        "decision.title": "صنع القرار المشترك",
        "consent.title": "موافقة استخدام البيانات",
        "report.generate": "إنشاء تقرير",
        "common.save": "حفظ",
        "common.cancel": "إلغاء",
        "common.submit": "إرسال",
        "common.loading": "جاري التحميل...",
        "common.error": "حدث خطأ",
        "common.success": "نجاح",
    },
}


class I18nService:
    """Internationalization service for translation management."""

    def __init__(self, default_language: Language = Language.EN):
        self.default_language = default_language
        self.current_language = default_language
        self.translations = TRANSLATIONS
        self.fallback_chain: dict[Language, list[Language]] = {
            Language.ES: [Language.PT, Language.EN],
            Language.PT: [Language.ES, Language.EN],
            Language.FR: [Language.EN],
            Language.DE: [Language.EN],
            Language.ZH: [Language.EN],
            Language.JA: [Language.EN],
            Language.KO: [Language.EN],
            Language.AR: [Language.EN],
            Language.HI: [Language.EN],
        }

    def t(self, key: str, language: Language | None = None, **kwargs: Any) -> str:
        lang = language or self.current_language

        # Try current language
        value = self.translations.get(lang, {}).get(key)
        if value:
            return value.format(**kwargs) if kwargs else value

        # Try fallback chain
        for fallback_lang in self.fallback_chain.get(lang, []):
            value = self.translations.get(fallback_lang, {}).get(key)
            if value:
                return value.format(**kwargs) if kwargs else value

        # Return key itself as last resort
        return key

    def set_language(self, language: Language) -> None:
        self.current_language = language

    def get_direction(self, language: Language | None = None) -> TextDirection:
        lang = language or self.current_language
        return LANGUAGE_CONFIG.get(lang, {}).get("direction", TextDirection.LTR)

    def get_available_languages(self) -> list[dict[str, str]]:
        return [
            {
                "code": lang.value,
                "name": config["name"],
                "native_name": config["native_name"],
                "direction": config["direction"].value,
            }
            for lang, config in LANGUAGE_CONFIG.items()
        ]

    def get_completion_stats(self) -> dict[str, dict[str, Any]]:
        en_keys = set(self.translations.get(Language.EN, {}).keys())
        stats = {}
        for lang in Language:
            lang_keys = set(self.translations.get(lang, {}).keys())
            translated = len(lang_keys & en_keys)
            total = len(en_keys)
            stats[lang.value] = {
                "translated": translated,
                "total": total,
                "percentage": translated / total * 100 if total > 0 else 0,
                "missing": sorted(en_keys - lang_keys),
            }
        return stats

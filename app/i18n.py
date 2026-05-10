"""
Lightweight i18n helper.

The course requirement is to expose an English/Turkish language toggle in
the UI. Rather than pulling in the full Babel ``.po`` / ``.mo`` toolchain
(which would require installing ``pybabel`` and compiling translation
catalogues for every change), we keep translations in a plain Python
dictionary indexed by message key.

This module:
    * defines every UI string in both English (default) and Turkish,
    * exposes a single ``translate(key, locale)`` function,
    * is registered as a Jinja global named ``t`` by the application
      factory, so templates can write ``{{ t('login.title') }}``.

Adding a new string:
    1. Pick a dotted key (e.g. ``"dashboard.welcome"``).
    2. Add the key to both ``EN`` and ``TR`` dictionaries below.
    3. Reference it from templates via ``{{ t('dashboard.welcome') }}``.
"""

EN: dict[str, str] = {
    # ---- Branding ------------------------------------------------------
    "brand.name": "Premium Municipal Reservation",
    "brand.tagline": "Theater. Cinema. Sports. Reserved with care.",

    # ---- Navigation ----------------------------------------------------
    "nav.home": "Home",
    "nav.events": "Events",
    "nav.dashboard": "Dashboard",
    "nav.admin": "Admin Panel",
    "nav.profile": "Profile",
    "nav.login": "Sign in",
    "nav.register": "Create account",
    "nav.logout": "Sign out",
    "nav.language": "Language",

    # ---- Generic actions ----------------------------------------------
    "action.submit": "Submit",
    "action.save": "Save",
    "action.cancel": "Cancel",
    "action.delete": "Delete",
    "action.edit": "Edit",
    "action.book": "Book a seat",
    "action.cancel_reservation": "Cancel reservation",
    "action.back": "Back",

    # ---- Auth ---------------------------------------------------------
    "auth.login.title": "Welcome back",
    "auth.login.subtitle": "Sign in to manage your reservations.",
    "auth.register.title": "Create your account",
    "auth.register.subtitle": "Join the city's premium reservation network.",
    "auth.email": "Email address",
    "auth.password": "Password",
    "auth.password_confirm": "Confirm password",
    "auth.full_name": "Full name",
    "auth.personal_data": "Phone or National ID (encrypted)",
    "auth.personal_data.help": "This value is encrypted with AES-256-GCM before storage.",
    "auth.login.cta": "Sign in",
    "auth.register.cta": "Create account",
    "auth.login.no_account": "No account yet?",
    "auth.login.register_link": "Register here",
    "auth.register.has_account": "Already a member?",
    "auth.register.login_link": "Sign in",
    "auth.flash.invalid": "Invalid email or password.",
    "auth.flash.logged_in": "Welcome, you are now signed in.",
    "auth.flash.logged_out": "You have been signed out.",
    "auth.flash.registered": "Account created. Please sign in.",
    "auth.flash.email_taken": "An account with this email already exists.",

    # ---- Home / public ------------------------------------------------
    "home.hero.title": "City reservations, reimagined.",
    "home.hero.body": "A premium, secure platform to book Theater, Cinema and Sports sessions offered by the municipality.",
    "home.hero.cta": "Browse events",
    "home.feature.security": "Bank-grade security",
    "home.feature.security.body": "Bcrypt password hashing, AES-256-GCM encryption and strict role-based access control.",
    "home.feature.experience": "Premium experience",
    "home.feature.experience.body": "A clean, dark-themed interface designed for clarity and speed.",
    "home.feature.bilingual": "Bilingual",
    "home.feature.bilingual.body": "Switch between English and Turkish at any time.",

    # ---- Events listing -----------------------------------------------
    "events.title": "Upcoming events",
    "events.subtitle": "Pick a session and reserve your seat.",
    "events.empty": "No upcoming events at the moment.",
    "events.capacity": "Capacity",
    "events.remaining": "Seats left",
    "events.full": "Sold out",
    "events.when": "Date",
    "events.category": "Category",

    # ---- Dashboard ----------------------------------------------------
    "dashboard.user.title": "Your reservations",
    "dashboard.user.subtitle": "Active and historical bookings linked to your account.",
    "dashboard.user.empty": "You have no reservations yet.",
    "dashboard.admin.title": "Administrator console",
    "dashboard.admin.subtitle": "Manage events, capacities and citizens' reservations.",
    "dashboard.stats.users": "Registered users",
    "dashboard.stats.events": "Active events",
    "dashboard.stats.reservations": "Total reservations",
    "dashboard.stats.categories": "Categories",

    # ---- Profile ------------------------------------------------------
    "profile.title": "Your profile",
    "profile.subtitle": "Encrypted data is decrypted only for you, in memory, on render.",
    "profile.role": "Role",
    "profile.created": "Member since",

    # ---- Admin --------------------------------------------------------
    "admin.events.title": "Manage events",
    "admin.events.new": "Create event",
    "admin.event.title": "Event title",
    "admin.event.description": "Description",
    "admin.event.subcategory": "Sub-category",
    "admin.event.datetime": "Date & time",
    "admin.event.capacity": "Capacity",
    "admin.reservations.title": "All reservations",
    "admin.flash.event_created": "Event created successfully.",
    "admin.flash.event_updated": "Event updated successfully.",
    "admin.flash.event_deleted": "Event deleted.",

    # ---- Reservation flashes ------------------------------------------
    "reservation.flash.created": "Reservation confirmed.",
    "reservation.flash.cancelled": "Reservation cancelled.",
    "reservation.flash.full": "This event is fully booked.",
    "reservation.flash.duplicate": "You already have a reservation for this event.",

    # ---- Errors -------------------------------------------------------
    "error.401.title": "Authentication required",
    "error.401.body": "You must sign in to view this page.",
    "error.403.title": "Access denied",
    "error.403.body": "Your role does not permit this action.",
    "error.404.title": "Page not found",
    "error.404.body": "The resource you requested could not be located.",

    # ---- Footer -------------------------------------------------------
    "footer.security": "Secured with Bcrypt + AES-256-GCM + RBAC",
    "footer.copyright": "Premium Municipal Reservation System",
}


TR: dict[str, str] = {
    # ---- Branding ------------------------------------------------------
    "brand.name": "Premium Belediye Rezervasyon",
    "brand.tagline": "Tiyatro. Sinema. Spor. Özenle rezerve edin.",

    # ---- Navigation ----------------------------------------------------
    "nav.home": "Ana Sayfa",
    "nav.events": "Etkinlikler",
    "nav.dashboard": "Panel",
    "nav.admin": "Yönetici Paneli",
    "nav.profile": "Profil",
    "nav.login": "Giriş yap",
    "nav.register": "Hesap oluştur",
    "nav.logout": "Çıkış yap",
    "nav.language": "Dil",

    # ---- Generic actions ----------------------------------------------
    "action.submit": "Gönder",
    "action.save": "Kaydet",
    "action.cancel": "İptal",
    "action.delete": "Sil",
    "action.edit": "Düzenle",
    "action.book": "Yer ayırt",
    "action.cancel_reservation": "Rezervasyonu iptal et",
    "action.back": "Geri",

    # ---- Auth ---------------------------------------------------------
    "auth.login.title": "Tekrar hoş geldiniz",
    "auth.login.subtitle": "Rezervasyonlarınızı yönetmek için giriş yapın.",
    "auth.register.title": "Hesabınızı oluşturun",
    "auth.register.subtitle": "Şehrin premium rezervasyon ağına katılın.",
    "auth.email": "E-posta adresi",
    "auth.password": "Şifre",
    "auth.password_confirm": "Şifre (tekrar)",
    "auth.full_name": "Ad Soyad",
    "auth.personal_data": "Telefon veya T.C. Kimlik No (şifrelenir)",
    "auth.personal_data.help": "Bu değer kayıttan önce AES-256-GCM ile şifrelenir.",
    "auth.login.cta": "Giriş yap",
    "auth.register.cta": "Hesap oluştur",
    "auth.login.no_account": "Hesabınız yok mu?",
    "auth.login.register_link": "Buradan kayıt olun",
    "auth.register.has_account": "Zaten üye misiniz?",
    "auth.register.login_link": "Giriş yapın",
    "auth.flash.invalid": "Geçersiz e-posta veya şifre.",
    "auth.flash.logged_in": "Hoş geldiniz, giriş yaptınız.",
    "auth.flash.logged_out": "Çıkış yaptınız.",
    "auth.flash.registered": "Hesap oluşturuldu. Lütfen giriş yapın.",
    "auth.flash.email_taken": "Bu e-posta ile zaten bir hesap var.",

    # ---- Home / public ------------------------------------------------
    "home.hero.title": "Şehir rezervasyonları yeniden tasarlandı.",
    "home.hero.body": "Belediyenin sunduğu Tiyatro, Sinema ve Spor seanslarını rezerve etmek için premium ve güvenli bir platform.",
    "home.hero.cta": "Etkinliklere göz at",
    "home.feature.security": "Banka düzeyinde güvenlik",
    "home.feature.security.body": "Bcrypt parola özetleme, AES-256-GCM şifreleme ve sıkı rol tabanlı erişim kontrolü.",
    "home.feature.experience": "Premium deneyim",
    "home.feature.experience.body": "Hız ve netlik için tasarlanmış, koyu temalı zarif bir arayüz.",
    "home.feature.bilingual": "İki dilli",
    "home.feature.bilingual.body": "İngilizce ve Türkçe arasında istediğiniz an geçiş yapın.",

    # ---- Events listing -----------------------------------------------
    "events.title": "Yaklaşan etkinlikler",
    "events.subtitle": "Bir seans seçin ve yerinizi ayırtın.",
    "events.empty": "Şu anda yaklaşan bir etkinlik yok.",
    "events.capacity": "Kapasite",
    "events.remaining": "Kalan koltuk",
    "events.full": "Tükendi",
    "events.when": "Tarih",
    "events.category": "Kategori",

    # ---- Dashboard ----------------------------------------------------
    "dashboard.user.title": "Rezervasyonlarınız",
    "dashboard.user.subtitle": "Hesabınıza bağlı aktif ve geçmiş rezervasyonlar.",
    "dashboard.user.empty": "Henüz bir rezervasyonunuz yok.",
    "dashboard.admin.title": "Yönetici konsolu",
    "dashboard.admin.subtitle": "Etkinlikleri, kapasiteleri ve vatandaş rezervasyonlarını yönetin.",
    "dashboard.stats.users": "Kayıtlı kullanıcı",
    "dashboard.stats.events": "Aktif etkinlik",
    "dashboard.stats.reservations": "Toplam rezervasyon",
    "dashboard.stats.categories": "Kategoriler",

    # ---- Profile ------------------------------------------------------
    "profile.title": "Profiliniz",
    "profile.subtitle": "Şifreli veriler yalnızca sizin için, bellekte, render anında çözülür.",
    "profile.role": "Rol",
    "profile.created": "Üyelik tarihi",

    # ---- Admin --------------------------------------------------------
    "admin.events.title": "Etkinlik yönetimi",
    "admin.events.new": "Yeni etkinlik oluştur",
    "admin.event.title": "Etkinlik adı",
    "admin.event.description": "Açıklama",
    "admin.event.subcategory": "Alt kategori",
    "admin.event.datetime": "Tarih ve saat",
    "admin.event.capacity": "Kapasite",
    "admin.reservations.title": "Tüm rezervasyonlar",
    "admin.flash.event_created": "Etkinlik başarıyla oluşturuldu.",
    "admin.flash.event_updated": "Etkinlik güncellendi.",
    "admin.flash.event_deleted": "Etkinlik silindi.",

    # ---- Reservation flashes ------------------------------------------
    "reservation.flash.created": "Rezervasyonunuz onaylandı.",
    "reservation.flash.cancelled": "Rezervasyonunuz iptal edildi.",
    "reservation.flash.full": "Bu etkinlik tamamen doldu.",
    "reservation.flash.duplicate": "Bu etkinlik için zaten bir rezervasyonunuz var.",

    # ---- Errors -------------------------------------------------------
    "error.401.title": "Kimlik doğrulama gerekli",
    "error.401.body": "Bu sayfayı görmek için giriş yapmalısınız.",
    "error.403.title": "Erişim reddedildi",
    "error.403.body": "Rolünüz bu işleme izin vermiyor.",
    "error.404.title": "Sayfa bulunamadı",
    "error.404.body": "İstenen kaynak bulunamadı.",

    # ---- Footer -------------------------------------------------------
    "footer.security": "Bcrypt + AES-256-GCM + RBAC ile güvende",
    "footer.copyright": "Premium Belediye Rezervasyon Sistemi",
}


CATALOGUES = {"en": EN, "tr": TR}


def translate(key: str, locale: str = "en") -> str:
    """
    Resolve a translation key for the requested locale.

    Falls back to the English value, then to the raw key, so a missing
    translation never crashes a template.
    """
    catalogue = CATALOGUES.get(locale, EN)
    return catalogue.get(key) or EN.get(key) or key

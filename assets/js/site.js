/* Menzely public-site interactions. Kept separate from HTML templates. */
(function () {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const FAVORITES_KEY = "menzely_web_favorites_v1";
  const FILTERS_KEY = "menzely_listing_filters_v3";
  let language = "ar";

  function readStorageJSON(storage, key, fallback) {
    try {
      const value = JSON.parse(storage.getItem(key) || "null");
      return value == null ? fallback : value;
    } catch (_) {
      return fallback;
    }
  }

  function readFavorites() {
    const values = readStorageJSON(localStorage, FAVORITES_KEY, []);
    return Array.isArray(values) ? values.map(String) : [];
  }

  function writeFavorites(values) {
    try { localStorage.setItem(FAVORITES_KEY, JSON.stringify(values)); } catch (_) {}
  }

  function readFilterState() {
    const state = readStorageJSON(sessionStorage, FILTERS_KEY, {});
    return state && typeof state === "object" ? state : {};
  }

  function saveFilterState() {
    const search = $("#property-search") || $("#listing-search");
    const country = $(".country-filter");
    const category = $("#active-category");
    const state = {
      query: search ? search.value : "",
      country: country ? country.value : "all",
      category: category ? category.value : "all"
    };
    try { sessionStorage.setItem(FILTERS_KEY, JSON.stringify(state)); } catch (_) {}
  }

  function restoreFilterState() {
    const state = readFilterState();
    const search = $("#property-search") || $("#listing-search");
    const country = $(".country-filter");
    const category = $("#active-category");
    if (search && typeof state.query === "string") search.value = state.query;
    if (country && typeof state.country === "string") country.value = state.country;
    if (category && typeof state.category === "string") category.value = state.category;
  }

  function showMessage(element, message, kind) {
    if (!element) return;
    element.textContent = message;
    element.className = "auth-message show " + (kind || "");
  }

  function syncFavoriteButtons() {
    const saved = readFavorites();
    $$("[data-favorite]").forEach((button) => {
      const card = button.closest("[data-property-id]");
      const active = !!card && saved.includes(card.dataset.propertyId);
      button.classList.toggle("is-favorite", active);
      button.setAttribute("aria-pressed", active ? "true" : "false");
      button.setAttribute("aria-label", active
        ? (language === "en" ? "Remove from favorites" : "إزالة من المفضلة")
        : (language === "en" ? "Add to favorites" : "أضف إلى المفضلة"));
    });
    const counter = $("#favorite-count");
    if (counter) counter.textContent = String(saved.length);
  }

  function filterListings() {
    const search = $("#property-search") || $("#listing-search");
    const query = (search?.value || "").trim().toLocaleLowerCase();
    const country = $(".country-filter")?.value || "all";
    const category = $("#active-category")?.value || "all";
    const favoritesPage = document.body.dataset.page === "favorites";
    const saved = readFavorites();
    let visible = 0;

    $$("[data-property-card]").forEach((card) => {
      const text = (card.dataset.search || card.textContent || "").toLocaleLowerCase();
      const matches = (!query || text.includes(query))
        && (country === "all" || card.dataset.country === country)
        && (category === "all" || card.dataset.category === category)
        && (!favoritesPage || saved.includes(card.dataset.propertyId));
      card.hidden = !matches;
      if (matches) visible += 1;
    });

    const count = $("#listing-count");
    if (count) count.textContent = language === "en" ? visible + " properties" : visible + " عقار";
    const empty = $("#favorites-empty");
    if (empty) empty.hidden = !(favoritesPage && visible === 0);

    $$("[data-category-filter]").forEach((button) => {
      button.classList.toggle("active", category === button.dataset.categoryFilter);
    });
    syncFavoriteButtons();
  }

  function toggleFavorite(button, event) {
    if (event) {
      event.preventDefault();
      event.stopPropagation();
    }
    const card = button.closest("[data-property-id]");
    const id = card?.dataset.propertyId || "";
    if (!id) return;
    const saved = readFavorites();
    const index = saved.indexOf(id);
    if (index === -1) saved.push(id);
    else saved.splice(index, 1);
    writeFavorites(saved);
    syncFavoriteButtons();
    if (document.body.dataset.page === "favorites") filterListings();
  }

  function applyLanguage(next) {
    language = next === "en" ? "en" : "ar";
    document.documentElement.lang = language;
    document.documentElement.dir = language === "en" ? "ltr" : "rtl";
    try { localStorage.setItem("menzely_lang", language); } catch (_) {}

    $$("[data-ar][data-en]").forEach((element) => {
      element.textContent = element.getAttribute(language === "en" ? "data-en" : "data-ar");
    });
    $$("[data-ar-placeholder][data-en-placeholder]").forEach((element) => {
      element.placeholder = element.getAttribute(language === "en" ? "data-en-placeholder" : "data-ar-placeholder");
    });

    const button = $("#language-toggle");
    if (button) button.textContent = language === "ar" ? "EN" : "عربي";
    filterListings();
  }

  function firebaseErrorText(error) {
    const messages = {
      "auth/operation-not-allowed": "فعّل Email/Password لتسجيل الحسابات وAnonymous لتسجيل طلبات التواصل في Firebase.",
      "auth/unauthorized-domain": "نطاق الموقع غير مضاف إلى Authorized domains في Firebase Authentication.",
      "auth/network-request-failed": "تعذر الاتصال بخدمة Firebase. تحقق من الإنترنت.",
      "auth/invalid-api-key": "مفتاح Firebase غير صحيح.",
      "auth/email-already-in-use": "هذا البريد الإلكتروني مسجل بالفعل.",
      "auth/invalid-email": "البريد الإلكتروني غير صحيح.",
      "auth/weak-password": "كلمة المرور يجب ألا تقل عن 6 أحرف.",
      "auth/user-not-found": "لا يوجد حساب بهذا البريد الإلكتروني.",
      "auth/wrong-password": "كلمة المرور غير صحيحة.",
      "auth/invalid-credential": "البريد الإلكتروني أو كلمة المرور غير صحيحين.",
      "auth/too-many-requests": "محاولات كثيرة. حاول مرة أخرى لاحقًا.",
      "permission-denied": "تم رفض الحفظ من Firestore. راجع قواعد قاعدة البيانات.",
      "failed-precondition": "قاعدة Firestore غير مهيأة. أنشئ قاعدة البيانات ثم انشر ملف firestore.rules.",
      "not-found": "قاعدة Firestore غير موجودة أو لم يتم إعدادها بعد.",
      "unavailable": "خدمة Firestore غير متاحة مؤقتًا. حاول مرة أخرى."
    };
    return messages[error?.code] || error?.message || "حدث خطأ غير متوقع. حاول مرة أخرى.";
  }

  async function waitForFirebase() {
    if (window.MENZELY_FIREBASE_READY) return await window.MENZELY_FIREBASE_READY;
    if (window.MENZELY_FIREBASE_ERROR) throw window.MENZELY_FIREBASE_ERROR;

    return await new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        reject(new Error("لم يتم تحميل Firebase. تأكد من إعدادات Firebase واتصال الإنترنت."));
      }, 15000);

      window.addEventListener("menzely-firebase-ready", async () => {
        clearTimeout(timeout);
        try { resolve(await window.MENZELY_FIREBASE_READY); }
        catch (error) { reject(error); }
      }, { once: true });

      window.addEventListener("menzely-firebase-error", () => {
        clearTimeout(timeout);
        reject(window.MENZELY_FIREBASE_ERROR || new Error("تعذر تشغيل Firebase."));
      }, { once: true });
    });
  }

  function setAccountTab(mode) {
    const login = mode !== "register";
    const loginForm = $("#login-form");
    const registerForm = $("#register-form");
    if (loginForm) loginForm.hidden = !login;
    if (registerForm) registerForm.hidden = login;

    $("#auth-login-tab")?.classList.toggle("active-login", login);
    $("#auth-register-tab")?.classList.toggle("active-register", !login);
    const message = $("#auth-message");
    if (message) {
      message.className = "auth-message";
      message.textContent = "";
    }
  }

  async function submitAccountForm(event, mode) {
    event.preventDefault();
    const form = event.currentTarget;
    const button = $("button[type='submit']", form);
    if (!button) return;

    const originalText = button.textContent;
    button.disabled = true;
    button.textContent = language === "en" ? "Please wait…" : "جارٍ التنفيذ…";
    const feedback = $("#auth-message");

    try {
      const api = await waitForFirebase();
      if (mode === "login") {
        const email = $("#login-email")?.value.trim() || "";
        const password = $("#login-password")?.value || "";
        const user = await api.signIn(email, password);
        showMessage(feedback,
          (language === "en" ? "Signed in as " : "تم تسجيل الدخول باسم ") + (user.displayName || user.email || ""),
          "success");
      } else {
        const data = {
          displayName: $("#register-name")?.value.trim() || "",
          phone: $("#register-phone")?.value.trim() || "",
          email: $("#register-email")?.value.trim() || "",
          password: $("#register-password")?.value || "",
          accountType: $("#register-type")?.value || "buyer"
        };
        if (!data.displayName || !data.phone || !data.email || data.password.length < 6) {
          throw new Error("أكمل البيانات المطلوبة واستخدم كلمة مرور من 6 أحرف على الأقل.");
        }

        const result = typeof api.registerWithResult === "function"
          ? await api.registerWithResult(data)
          : { user: await api.register(data), profileSaved: true };
        if (result && result.profileSaved === false) {
          showMessage(feedback, "تم إنشاء حساب الدخول، لكن تعذر حفظ الملف الشخصي في Firestore. الحساب موجود ويمكنك تسجيل الدخول.", "error");
        } else {
          showMessage(feedback, language === "en" ? "Your account has been created." : "تم إنشاء حسابك بنجاح.", "success");
        }
      }
    } catch (error) {
      showMessage(feedback, firebaseErrorText(error), "error");
    } finally {
      button.disabled = false;
      button.textContent = originalText;
    }
  }

  async function resetPassword() {
    const email = $("#login-email")?.value.trim() || "";
    const feedback = $("#auth-message");
    if (!email) {
      showMessage(feedback, language === "en" ? "Enter your email first." : "اكتب بريدك الإلكتروني أولًا ثم اضغط نسيت كلمة المرور.", "error");
      $("#login-email")?.focus();
      return;
    }

    const button = $("#reset-password");
    if (button) button.disabled = true;
    try {
      const api = await waitForFirebase();
      await api.resetPassword(email);
      showMessage(feedback, language === "en" ? "A password reset link has been sent." : "تم إرسال رابط استعادة كلمة المرور إلى بريدك.", "success");
    } catch (error) {
      showMessage(feedback, firebaseErrorText(error), "error");
    } finally {
      if (button) button.disabled = false;
    }
  }

  function normalizePhone(value) {
    return String(value || "")
      .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
      .replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
      .replace(/[^\d]/g, "");
  }

  async function submitPropertyLead(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const button = $("button[type='submit']", form);
    const feedback = $("#lead-feedback");
    const originalText = button?.textContent || "";
    const buyerName = $("#buyer-name")?.value.trim() || "";
    const buyerPhone = normalizePhone($("#buyer-phone")?.value || "");
    const propertyId = form.dataset.propertyId || "";
    const propertyCode = form.dataset.propertyCode || "";
    const propertyTitle = form.dataset.propertyTitle || "";
    const sellerPhone = normalizePhone(form.dataset.sellerPhone || "");
    const fallbackPhone = normalizePhone(form.dataset.fallbackPhone || "");

    if (buyerPhone.length < 8 || buyerPhone.length > 15) {
      showMessage(feedback, "اكتب رقم هاتف صحيحًا للمتابعة.", "error");
      return;
    }
    if (!buyerName || !propertyId || !propertyCode || !propertyTitle) {
      showMessage(feedback, "بيانات الطلب غير مكتملة. أعد تحميل صفحة العقار.", "error");
      return;
    }

    if (button) {
      button.disabled = true;
      button.textContent = "جارٍ تسجيل الطلب…";
    }

    try {
      const api = await waitForFirebase();
      const lead = await api.createPropertyLead({
        propertyId,
        propertyCode,
        propertyTitle,
        buyerName,
        buyerPhone,
        buyerEmail: ""
      });

      const message = [
        "مرحبًا، أنا عميل من موقع منزلي.",
        "أرغب في التواصل بشأن العقار رقم: " + propertyCode,
        "عنوان العقار: " + propertyTitle,
        "رقم متابعة الطلب: " + lead.leadCode,
        "اسم العميل: " + buyerName,
        "هاتف العميل: " + buyerPhone
      ].join("\n");
      const destination = sellerPhone || fallbackPhone;
      if (!destination) throw new Error("رقم واتساب التواصل غير مضبوط.");
      showMessage(feedback, "تم تسجيل طلبك برقم " + lead.leadCode + "، جارٍ فتح واتساب.", "success");
      window.location.href = "https://wa.me/" + destination + "?text=" + encodeURIComponent(message);
    } catch (error) {
      showMessage(feedback, firebaseErrorText(error), "error");
      if (button) {
        button.disabled = false;
        button.textContent = originalText;
      }
    }
  }

  function submitOwnerListing(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const value = (id) => $("#" + id)?.value.trim() || "";
    const message = [
      "السلام عليكم، أريد عرض عقار على موقع منزلي.",
      "عنوان العقار: " + value("owner-property-title"),
      "النوع: " + value("owner-property-type"),
      "الغرض: " + value("owner-property-status"),
      "الدولة: " + value("owner-property-country"),
      "المنطقة: " + value("owner-property-location"),
      "السعر المعلن: " + value("owner-property-price"),
      "المساحة: " + value("owner-property-area"),
      "رقم هاتف المعلن: " + value("owner-property-phone"),
      "الوصف: " + value("owner-property-description"),
      "رابط الخريطة: " + value("owner-property-maps"),
      "سأرسل صور العقار والمستندات في هذه المحادثة."
    ].join("\n");

    window.location.href = "https://wa.me/201016961083?text=" + encodeURIComponent(message);
  }

  function bindEvents() {
    $("#language-toggle")?.addEventListener("click", () => {
      applyLanguage(language === "ar" ? "en" : "ar");
    });

    $$(".country-filter").forEach((select) => {
      select.addEventListener("change", () => {
        $$(".country-filter").forEach((other) => { other.value = select.value; });
        saveFilterState();
        filterListings();
      });
    });

    $("#property-search")?.addEventListener("input", () => {
      saveFilterState();
      filterListings();
    });
    $("#listing-search")?.addEventListener("input", () => {
      saveFilterState();
      filterListings();
    });

    $$("[data-category-filter]").forEach((button) => {
      button.addEventListener("click", () => {
        const category = $("#active-category");
        if (category) category.value = button.dataset.categoryFilter || "all";
        saveFilterState();
        filterListings();
      });
    });

    document.addEventListener("click", (event) => {
      const button = event.target.closest && event.target.closest("[data-favorite]");
      if (button) toggleFavorite(button, event);
      const filterButton = event.target.closest && event.target.closest("[data-action='filter']");
      if (filterButton) {
        event.preventDefault();
        filterListings();
      }
    });

    $("#auth-login-tab")?.addEventListener("click", () => setAccountTab("login"));
    $("#auth-register-tab")?.addEventListener("click", () => setAccountTab("register"));
    $("#login-form")?.addEventListener("submit", (event) => submitAccountForm(event, "login"));
    $("#register-form")?.addEventListener("submit", (event) => submitAccountForm(event, "register"));
    $("#reset-password")?.addEventListener("click", resetPassword);

    $("#property-lead-form")?.addEventListener("submit", submitPropertyLead);
    $("#add-property-form")?.addEventListener("submit", submitOwnerListing);
  }

  function initialise() {
    try { language = localStorage.getItem("menzely_lang") || "ar"; } catch (_) {}
    restoreFilterState();
    bindEvents();
    applyLanguage(language);
    filterListings();
  }

  window.filterListings = filterListings;
  window.toggleMenzelyFavorite = toggleFavorite;
  window.addEventListener("pageshow", () => {
    restoreFilterState();
    filterListings();
    syncFavoriteButtons();
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initialise, { once: true });
  } else {
    initialise();
  }
})();

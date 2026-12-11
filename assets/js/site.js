/* Menzely website interactions. Loaded as an external file on every page. */
(function () {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const FAVORITES_KEY = "menzely_web_favorites_v1";
  const FILTERS_KEY = "menzely_listing_filters_v2";
  let language = "ar";

  function readJSON(storage, key, fallback) {
    try {
      const value = JSON.parse(storage.getItem(key) || "null");
      return value == null ? fallback : value;
    } catch (_) {
      return fallback;
    }
  }

  function readFavorites() {
    const value = readJSON(localStorage, FAVORITES_KEY, []);
    return Array.isArray(value) ? value.map(String) : [];
  }

  function writeFavorites(values) {
    try { localStorage.setItem(FAVORITES_KEY, JSON.stringify(values)); } catch (_) {}
  }

  function readFilterState() {
    const state = readJSON(sessionStorage, FILTERS_KEY, {});
    return state && typeof state === "object" ? state : {};
  }

  function saveFilterState() {
    const state = {
      query: ($("#property-search") || $("#listing-search"))?.value || "",
      country: $(".country-filter")?.value || "all",
      category: $("#active-category")?.value || "all"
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

  function syncFavoriteButtons() {
    const favorites = readFavorites();
    $$("[data-favorite]").forEach((button) => {
      const card = button.closest("[data-property-id]");
      const active = !!card && favorites.includes(card.dataset.propertyId);
      button.classList.toggle("is-favorite", active);
      button.setAttribute("aria-pressed", active ? "true" : "false");
      button.setAttribute("aria-label", active
        ? (language === "en" ? "Remove from favorites" : "إزالة من المفضلة")
        : (language === "en" ? "Add to favorites" : "أضف إلى المفضلة"));
    });
    const count = $("#favorite-count");
    if (count) count.textContent = String(favorites.length);
  }

  function filterListings() {
    const search = $("#property-search") || $("#listing-search");
    const query = (search?.value || "").trim().toLocaleLowerCase();
    const country = $(".country-filter")?.value || "all";
    const category = $("#active-category")?.value || "all";
    const page = document.body.dataset.page || "";
    const favorites = readFavorites();
    let visible = 0;

    $$("[data-property-card]").forEach((card) => {
      const haystack = (card.dataset.search || card.textContent || "").toLocaleLowerCase();
      const matchesQuery = !query || haystack.includes(query);
      const matchesCountry = country === "all" || card.dataset.country === country;
      const matchesCategory = category === "all" || card.dataset.category === category;
      const matchesFavorites = page !== "favorites" || favorites.includes(card.dataset.propertyId);
      const show = matchesQuery && matchesCountry && matchesCategory && matchesFavorites;
      card.hidden = !show;
      if (show) visible += 1;
    });

    const count = $("#listing-count");
    if (count) {
      count.textContent = language === "en" ? visible + " properties" : visible + " عقار";
    }

    const empty = $("#favorites-empty");
    if (empty) empty.hidden = !(page === "favorites" && visible === 0);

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
    if (!card) return;
    const id = String(card.dataset.propertyId || "");
    if (!id) return;
    const favorites = readFavorites();
    const index = favorites.indexOf(id);
    if (index === -1) favorites.push(id);
    else favorites.splice(index, 1);
    writeFavorites(favorites);
    syncFavoriteButtons();
    if (document.body.dataset.page === "favorites") filterListings();
  }

  function applyLanguage(nextLanguage) {
    language = nextLanguage === "en" ? "en" : "ar";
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

  function showAuthMessage(message, kind) {
    const element = $("#auth-message");
    if (!element) return;
    element.textContent = message;
    element.className = "auth-message show " + (kind || "");
  }

  async function waitForFirebase() {
    for (let attempt = 0; attempt < 80; attempt += 1) {
      if (window.MENZELY_FIREBASE_READY) return await window.MENZELY_FIREBASE_READY;
      if (window.MENZELY_FIREBASE_ERROR) throw new Error("تعذر تحميل خدمة الحسابات. تحقق من الاتصال.");
      await new Promise((resolve) => setTimeout(resolve, 250));
    }
    throw new Error(language === "en" ? "Account service did not load." : "خدمة الحساب لم تكتمل. تحقق من الاتصال ثم أعد المحاولة.");
  }

  function authError(error) {
    const errors = {
      "auth/email-already-in-use": "هذا البريد مسجل بالفعل.",
      "auth/invalid-email": "البريد الإلكتروني غير صحيح.",
      "auth/weak-password": "كلمة المرور يجب ألا تقل عن 6 أحرف.",
      "auth/user-not-found": "لا يوجد حساب بهذا البريد.",
      "auth/wrong-password": "كلمة المرور غير صحيحة.",
      "auth/invalid-credential": "البريد أو كلمة المرور غير صحيحين.",
      "auth/too-many-requests": "محاولات كثيرة. حاول لاحقًا.",
      "auth/operation-not-allowed": "يجب تفعيل Email/Password في Firebase.",
      "auth/network-request-failed": "تعذر الاتصال بالإنترنت."
    };
    return errors[error?.code] || error?.message || "تعذر إكمال العملية. حاول مرة أخرى.";
  }

  function setAuthTab(mode) {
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

    try {
      const api = await waitForFirebase();
      if (mode === "login") {
        const email = $("#login-email")?.value.trim() || "";
        const password = $("#login-password")?.value || "";
        const user = await api.signIn(email, password);
        showAuthMessage(language === "en" ? "Signed in successfully." : "تم تسجيل الدخول بنجاح.", "success");
        const welcome = $("#account-welcome");
        if (welcome) {
          welcome.hidden = false;
          welcome.textContent = (language === "en" ? "Signed in as " : "تم تسجيل الدخول باسم ") + (user.displayName || user.email || "");
        }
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
        await api.register(data);
        showAuthMessage(language === "en" ? "Your account has been created." : "تم إنشاء حسابك بنجاح.", "success");
        const welcome = $("#account-welcome");
        if (welcome) {
          welcome.hidden = false;
          welcome.textContent = language === "en" ? "Your account is ready." : "حسابك أصبح جاهزًا.";
        }
      }
    } catch (error) {
      showAuthMessage(authError(error), "error");
    } finally {
      button.disabled = false;
      button.textContent = originalText;
    }
  }

  async function resetPassword() {
    const email = $("#login-email")?.value.trim() || "";
    if (!email) {
      showAuthMessage(language === "en" ? "Enter your email first." : "اكتب بريدك الإلكتروني أولًا ثم اضغط نسيت كلمة المرور.", "error");
      return;
    }
    const button = $("#reset-password");
    if (button) button.disabled = true;
    try {
      const api = await waitForFirebase();
      await api.resetPassword(email);
      showAuthMessage(language === "en" ? "A password reset link has been sent to your email." : "تم إرسال رابط إعادة تعيين كلمة المرور إلى بريدك.", "success");
    } catch (error) {
      showAuthMessage(authError(error), "error");
    } finally {
      if (button) button.disabled = false;
    }
  }

  function bindEvents() {
    $("#language-toggle")?.addEventListener("click", () => applyLanguage(language === "ar" ? "en" : "ar"));

    $$(".country-filter").forEach((select) => {
      select.addEventListener("change", () => {
        $$(".country-filter").forEach((other) => { other.value = select.value; });
        saveFilterState();
        filterListings();
      });
    });

    $("#property-search")?.addEventListener("input", () => { saveFilterState(); filterListings(); });
    $("#listing-search")?.addEventListener("input", () => { saveFilterState(); filterListings(); });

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
    });

    $("#auth-login-tab")?.addEventListener("click", () => setAuthTab("login"));
    $("#auth-register-tab")?.addEventListener("click", () => setAuthTab("register"));
    $("#login-form")?.addEventListener("submit", (event) => submitAccountForm(event, "login"));
    $("#register-form")?.addEventListener("submit", (event) => submitAccountForm(event, "register"));
    $("#reset-password")?.addEventListener("click", resetPassword);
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

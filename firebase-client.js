/* Menzely Firebase bootstrap with visible error reporting if a CDN import fails. */
window.MENZELY_FIREBASE_LOADING = true;
(async function initializeMenzelyFirebase() {
  try {
    const [appModule, authModule, firestoreModule] = await Promise.all([
      import("https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js"),
      import("https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js"),
      import("https://www.gstatic.com/firebasejs/13.4.0/firebase-firestore.js")
    ]);
    const { initializeApp } = appModule;
    const {
      getAuth, setPersistence, browserLocalPersistence, createUserWithEmailAndPassword,
      signInWithEmailAndPassword, sendPasswordResetEmail, signInAnonymously, signOut,
      updateProfile, updatePassword, reauthenticateWithCredential, EmailAuthProvider, onAuthStateChanged
    } = authModule;
    const {
      getFirestore, doc, setDoc, getDoc, addDoc, collection, query, where, getDocs,
      serverTimestamp
    } = firestoreModule;

// Public web-app configuration. Protect data with Authentication and Firestore Rules.
const firebaseConfig = {
  apiKey: "AIzaSyC5ift4br7uXUSDowXd_4r-2S6PdKLNVGE",
  authDomain: "my-house-cab32.firebaseapp.com",
  projectId: "my-house-cab32",
  storageBucket: "my-house-cab32.firebasestorage.app",
  messagingSenderId: "89783664119",
  appId: "1:89783664119:web:9110748a2c8357d1b542f2",
  measurementId: "G-CZKRG3KMTK"
};

const firebaseApp = initializeApp(firebaseConfig);
const auth = getAuth(firebaseApp);
const db = getFirestore(firebaseApp);

try {
  await setPersistence(auth, browserLocalPersistence);
} catch (error) {
  console.warn("Menzely: browser persistence unavailable; Firebase default persistence will be used.", error);
}

// Account sessions last three days from the last successful sign-in on this device.
const SESSION_DURATION_MS = 3 * 24 * 60 * 60 * 1000;
const SESSION_POLICY_VERSION = "3-days-v1";
const SESSION_EXPIRY_PREFIX = "menzely_session_expires_";
const SESSION_VERSION_PREFIX = "menzely_session_version_";
const LAST_LOGIN_EMAIL_KEY = "menzely_last_email";
const REQUIRE_LOGIN_AFTER_EXPIRY_KEY = "menzely_require_login_after_expiry";

function sessionExpiryKey(user) {
  return SESSION_EXPIRY_PREFIX + user.uid;
}

function sessionVersionKey(user) {
  return SESSION_VERSION_PREFIX + user.uid;
}

function readSessionVersion(user) {
  try { return localStorage.getItem(sessionVersionKey(user)) || ""; } catch (_) { return ""; }
}

function markLoginRequiredAfterExpiry(user) {
  try {
    if (user && user.email) localStorage.setItem(LAST_LOGIN_EMAIL_KEY, user.email);
    localStorage.setItem(REQUIRE_LOGIN_AFTER_EXPIRY_KEY, "1");
  } catch (_) {}
}

function readSessionExpiry(user) {
  try {
    return Number(localStorage.getItem(sessionExpiryKey(user))) || 0;
  } catch (_) {
    return 0;
  }
}

function writeSessionExpiry(user, expiresAt) {
  try {
    localStorage.setItem(sessionExpiryKey(user), String(expiresAt));
  } catch (error) {
    console.warn("Menzely: could not store the login expiry on this device.", error);
  }
}

function clearSessionExpiry(user) {
  if (!user) return;
  try {
    localStorage.removeItem(sessionExpiryKey(user));
    localStorage.removeItem(sessionVersionKey(user));
  } catch (_) {}
}

function beginUserSession(user) {
  if (!user) return;
  writeSessionExpiry(user, Date.now() + SESSION_DURATION_MS);
  try {
    localStorage.setItem(sessionVersionKey(user), SESSION_POLICY_VERSION);
    if (user.email) localStorage.setItem(LAST_LOGIN_EMAIL_KEY, user.email);
    localStorage.removeItem(REQUIRE_LOGIN_AFTER_EXPIRY_KEY);
  } catch (_) {}
}

async function validateRestoredUser(user) {
  if (!user) return null;
  let expiresAt = readSessionExpiry(user);
  // Migrate previous session records to the new three-day policy exactly once.
  if (readSessionVersion(user) !== SESSION_POLICY_VERSION || !expiresAt) {
    beginUserSession(user);
    expiresAt = readSessionExpiry(user);
  }
  if (expiresAt && Date.now() >= expiresAt) {
    markLoginRequiredAfterExpiry(user);
    clearSessionExpiry(user);
    try { await signOut(auth); } catch (error) {
      console.warn("Menzely: could not complete expired-session sign out.", error);
    }
    window.dispatchEvent(new Event("menzely-session-expired"));
    return null;
  }
  return user;
}

const initialAuthState = new Promise((resolve) => {
  const unsubscribe = onAuthStateChanged(auth, (user) => {
    unsubscribe();
    resolve(user);
  });
});
const authReady = initialAuthState.then(validateRestoredUser);

// Also enforce the expiry while the app remains open, and immediately on resume.
let sessionMonitor = null;
async function checkActiveSession() {
  const user = auth.currentUser;
  if (!user) return;
  const expiresAt = readSessionExpiry(user);
  if (!expiresAt) {
    beginUserSession(user);
    return;
  }
  if (Date.now() < expiresAt) return;

  markLoginRequiredAfterExpiry(user);
  clearSessionExpiry(user);
  if (sessionMonitor) {
    clearInterval(sessionMonitor);
    sessionMonitor = null;
  }
  try { await signOut(auth); } catch (error) {
    console.warn("Menzely: expired-session sign out failed.", error);
  }
  window.dispatchEvent(new Event("menzely-session-expired"));
}

onAuthStateChanged(auth, (user) => {
  if (sessionMonitor) {
    clearInterval(sessionMonitor);
    sessionMonitor = null;
  }
  if (user) {
    if (!readSessionExpiry(user)) beginUserSession(user);
    sessionMonitor = setInterval(checkActiveSession, 60 * 1000);
  }
});
document.addEventListener("visibilitychange", checkActiveSession);

async function registerAccount({ displayName, phone, email, accountType, password }) {
  const safeType = ["buyer", "owner", "broker"].includes(accountType) ? accountType : "buyer";
  const credential = await createUserWithEmailAndPassword(auth, email.trim(), password);
  beginUserSession(credential.user);
  let profileSaved = true;
  try {
    await updateProfile(credential.user, { displayName: displayName.trim() });
    await setDoc(doc(db, "users", credential.user.uid), {
      uid: credential.user.uid,
      displayName: displayName.trim(),
      email: credential.user.email || email.trim(),
      phone: phone.trim(),
      accountType: safeType,
      createdAt: serverTimestamp(),
      updatedAt: serverTimestamp()
    });
  } catch (error) {
    profileSaved = false;
    console.error("Menzely: account exists but profile data could not be saved to Firestore.", error);
  }
  return { user: credential.user, profileSaved };
}

const api = {
  authReady,
  app: firebaseApp,
  auth,
  db,

  currentUser() {
    return auth.currentUser;
  },

  onAuthStateChanged(callback) {
    return onAuthStateChanged(auth, callback);
  },

  async register(input) {
    const result = await registerAccount(input);
    return result.user; // Preserve the original app's register() return contract.
  },

  async registerWithResult(input) {
    return await registerAccount(input);
  },

  async signIn(email, password) {
    const credential = await signInWithEmailAndPassword(auth, email.trim(), password);
    beginUserSession(credential.user);
    return credential.user;
  },

  async resetPassword(email) {
    await sendPasswordResetEmail(auth, email.trim());
  },

  async updateMyProfile({ displayName, phone, accountType }) {
    const user = auth.currentUser;
    if (!user) {
      const error = new Error("يجب تسجيل الدخول أولًا.");
      error.code = "auth/unauthenticated";
      throw error;
    }
    const safe = {
      displayName: String(displayName || "").trim().slice(0, 80),
      phone: String(phone || "").replace(/[^0-9]/g, "").slice(0, 18),
      accountType: ["buyer", "owner", "broker"].includes(accountType) ? accountType : "buyer"
    };
    if (safe.displayName.length < 2 || safe.phone.length < 8) throw new Error("الاسم أو رقم الهاتف غير صحيح.");
    const ref = doc(db, "users", user.uid);
    const existing = await getDoc(ref);
    if (existing.exists()) {
      await setDoc(ref, { ...safe, updatedAt: serverTimestamp() }, { merge: true });
    } else {
      await setDoc(ref, {
        uid: user.uid, ...safe, email: user.email || "",
        createdAt: serverTimestamp(), updatedAt: serverTimestamp()
      });
    }
    await updateProfile(user, { displayName: safe.displayName });
    return safe;
  },

  async changePassword(currentPassword, newPassword) {
    const user = auth.currentUser;
    if (!user || !user.email) {
      const error = new Error("سجّل الدخول بالبريد وكلمة المرور أولًا.");
      error.code = "auth/unauthenticated";
      throw error;
    }
    const credential = EmailAuthProvider.credential(user.email, currentPassword);
    await reauthenticateWithCredential(user, credential);
    await updatePassword(user, newPassword);
  },

  async createPropertyLead({ propertyId, propertyCode, propertyTitle, buyerName, buyerPhone, buyerEmail = "" }) {
    const safe = {
      propertyId: String(propertyId || "").slice(0, 180),
      propertyCode: String(propertyCode || "").slice(0, 24),
      propertyTitle: String(propertyTitle || "").slice(0, 180),
      buyerName: String(buyerName || "").trim().slice(0, 80),
      buyerPhone: String(buyerPhone || "").replace(/[^0-9]/g, "").slice(0, 18),
      buyerEmail: String(buyerEmail || "").trim().slice(0, 120)
    };
    if (!safe.propertyId || !safe.propertyCode || !safe.propertyTitle || !safe.buyerName || safe.buyerPhone.length < 8) {
      throw new Error("بيانات طلب التواصل غير مكتملة.");
    }

    let user = auth.currentUser;
    if (!user) {
      const anonymousCredential = await signInAnonymously(auth);
      user = anonymousCredential.user;
    }

    const leadRef = doc(collection(db, "propertyLeads"));
    const leadCode = "LD-" + leadRef.id.slice(-8).toUpperCase();
    await setDoc(leadRef, {
      leadId: leadRef.id,
      leadCode,
      uid: user.uid,
      propertyId: safe.propertyId,
      propertyCode: safe.propertyCode,
      propertyTitle: safe.propertyTitle,
      buyerName: safe.buyerName,
      buyerPhone: safe.buyerPhone,
      buyerEmail: safe.buyerEmail,
      source: "website",
      status: "new",
      createdAt: serverTimestamp()
    });
    return { id: leadRef.id, leadCode };
  },

  async signOut() {
    clearSessionExpiry(auth.currentUser);
    try { localStorage.removeItem(REQUIRE_LOGIN_AFTER_EXPIRY_KEY); } catch (_) {}
    await signOut(auth);
  },

  async getMyReservations() {
    const user = auth.currentUser;
    if (!user) return [];
    const requests = query(collection(db, "reservations"), where("uid", "==", user.uid));
    const snapshot = await getDocs(requests);
    return snapshot.docs.map((item) => ({ id: item.id, ...item.data() }));
  },

  async getProfile(userId) {
    const uid = userId || (auth.currentUser && auth.currentUser.uid);
    if (!uid) return null;
    const snapshot = await getDoc(doc(db, "users", uid));
    return snapshot.exists() ? snapshot.data() : null;
  },

  async createReservation(property) {
    const user = auth.currentUser;
    if (!user) {
      const error = new Error("يجب تسجيل الدخول أولاً.");
      error.code = "auth/unauthenticated";
      throw error;
    }
    if (!property || !property.id || !property.title) {
      throw new Error("بيانات العقار غير مكتملة ولا يمكن إرسال طلب المعاينة.");
    }
    const result = await addDoc(collection(db, "reservations"), {
      uid: user.uid,
      propertyId: String(property.id),
      propertyTitle: String(property.title).slice(0, 180),
      propertyLocation: String(property.location || "").slice(0, 240),
      propertyPrice: String(property.price || "").slice(0, 80),
      requestType: "viewing",
      status: "pending",
      createdAt: serverTimestamp()
    });
    return result.id;
  }
};

window.MENZELY_FIREBASE_READY = Promise.resolve(api);
window.MENZELY_FIREBASE_ERROR = null;
window.dispatchEvent(new Event("menzely-firebase-ready"));

  window.MENZELY_FIREBASE_LOADING = false;

  } catch (error) {
    window.MENZELY_FIREBASE_LOADING = false;
    window.MENZELY_FIREBASE_ERROR = error;
    console.error("Menzely: Firebase could not be initialized.", error);
    window.dispatchEvent(new Event("menzely-firebase-error"));
  }
})();

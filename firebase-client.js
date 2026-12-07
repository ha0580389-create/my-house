import { initializeApp } from "https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js";
import {
  getAuth,
  setPersistence,
  browserLocalPersistence,
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  sendPasswordResetEmail,
  signOut,
  updateProfile,
  onAuthStateChanged
} from "https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js";
import {
  getFirestore,
  doc,
  setDoc,
  getDoc,
  addDoc,
  collection,
  query,
  where,
  getDocs,
  serverTimestamp
} from "https://www.gstatic.com/firebasejs/13.4.0/firebase-firestore.js";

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

const authReady = new Promise((resolve) => {
  const unsubscribe = onAuthStateChanged(auth, (user) => {
    unsubscribe();
    resolve(user);
  });
});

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

  async register({ displayName, phone, email, accountType, password }) {
    const safeType = ["buyer", "owner", "broker"].includes(accountType) ? accountType : "buyer";
    const credential = await createUserWithEmailAndPassword(auth, email.trim(), password);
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
      error.menzelyAccountCreated = true;
      throw error;
    }
    return credential.user;
  },

  async signIn(email, password) {
    const credential = await signInWithEmailAndPassword(auth, email.trim(), password);
    return credential.user;
  },

  async resetPassword(email) {
    await sendPasswordResetEmail(auth, email.trim());
  },

  async signOut() {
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

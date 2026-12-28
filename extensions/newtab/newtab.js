const QUOTES = [
  {
    sk: "उद्यमेन हि सिध्यन्ति कार्याणि न मनोरथैः ।",
    en: "Through sincere effort alone are noble tasks accomplished, not by mere wishing.",
    src: "Hitopadesha"
  },
  {
    sk: "योगः कर्मसु कौशलम् ।",
    en: "Yoga is excellence in action — calm, focused craft without frantic attachment.",
    src: "Bhagavad Gita 2.50"
  },
  {
    sk: "शनैः शनैश्चलति पथिकः ।",
    en: "Step by steady step, the quiet traveler reaches the farthest summit.",
    src: "Subhashita"
  },
  {
    sk: "न हि ज्ञानेन सदृशं पवित्रमिह विद्यते ।",
    en: "Nothing in this world purifies the mind as deeply as sincere self-knowledge.",
    src: "Bhagavad Gita 4.38"
  },
  {
    sk: "संतोषः परमं सुखम् ।",
    en: "Contentment paired with steady effort is the highest form of peace.",
    src: "Mahabharata"
  }
];

const DEFAULT_ITEMS = [
  { id: 1, text: "20 min morning breath or walk", done: false },
  { id: 2, text: "45 min distraction-free deep craft", done: false },
  { id: 3, text: "Evening gratitude note", done: false }
];

const todayKey = () => new Date().toISOString().slice(0, 10);

const loadState = () => {
  try {
    const raw = localStorage.getItem("sankalp_newtab_state");
    if (raw) return JSON.parse(raw);
  } catch { /* ignore */ }
  return { date: todayKey(), quoteIdx: 0, intention: "", items: DEFAULT_ITEMS };
};

const saveState = (state) => {
  try { localStorage.setItem("sankalp_newtab_state", JSON.stringify(state)); } catch { /* ignore */ }
};

let state = loadState();
if (state.date !== todayKey()) {
  state.date = todayKey();
  state.items = (state.items || DEFAULT_ITEMS).map((i) => ({ ...i, done: false }));
  state.quoteIdx = ((state.quoteIdx || 0) + 1) % QUOTES.length;
  saveState(state);
}

const clockEl = document.getElementById("clock");
const updateClock = () => {
  clockEl.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
};
updateClock();
setInterval(updateClock, 15000);

const renderQuote = () => {
  const q = QUOTES[state.quoteIdx % QUOTES.length];
  document.getElementById("shloka").textContent = q.sk;
  document.getElementById("meaning").textContent = `“${q.en}”`;
  document.getElementById("source").textContent = `— ${q.src}`;
};
renderQuote();

document.getElementById("next-quote").addEventListener("click", () => {
  state.quoteIdx = (state.quoteIdx + 1) % QUOTES.length;
  saveState(state);
  renderQuote();
});

const intentionInput = document.getElementById("intention");
intentionInput.value = state.intention || "";
intentionInput.addEventListener("input", () => {
  state.intention = intentionInput.value;
  saveState(state);
});

const listEl = document.getElementById("checklist");
const renderList = () => {
  listEl.innerHTML = "";
  for (const item of state.items) {
    const li = document.createElement("li");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = Boolean(item.done);
    cb.addEventListener("change", () => {
      item.done = cb.checked;
      saveState(state);
      renderList();
    });
    const span = document.createElement("span");
    span.textContent = item.text;
    if (item.done) span.className = "done";
    const del = document.createElement("button");
    del.type = "button";
    del.className = "del-btn";
    del.textContent = "×";
    del.setAttribute("aria-label", "Remove item");
    del.addEventListener("click", () => {
      state.items = state.items.filter((x) => x.id !== item.id);
      saveState(state);
      renderList();
    });
    li.append(cb, span, del);
    listEl.appendChild(li);
  }
};
renderList();

document.getElementById("add-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const inp = document.getElementById("add-input");
  const text = inp.value.trim();
  if (!text) return;
  state.items.push({ id: Date.now(), text, done: false });
  inp.value = "";
  saveState(state);
  renderList();
});

document.getElementById("reset-checks").addEventListener("click", () => {
  state.items = state.items.map((i) => ({ ...i, done: false }));
  saveState(state);
  renderList();
});

// 25-minute Dhyana Focus countdown
let secondsLeft = 25 * 60;
let timerHandle = null;
const timerEl = document.getElementById("timer");
const toggleBtn = document.getElementById("timer-toggle");

const renderTimer = () => {
  const m = Math.floor(secondsLeft / 60);
  const s = secondsLeft % 60;
  timerEl.textContent = `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
};

toggleBtn.addEventListener("click", () => {
  if (timerHandle) {
    clearInterval(timerHandle);
    timerHandle = null;
    toggleBtn.textContent = "Resume";
    return;
  }
  toggleBtn.textContent = "Pause";
  timerHandle = setInterval(() => {
    secondsLeft = Math.max(0, secondsLeft - 1);
    renderTimer();
    if (secondsLeft === 0) {
      clearInterval(timerHandle);
      timerHandle = null;
      toggleBtn.textContent = "Done ✓";
    }
  }, 1000);
});

document.getElementById("timer-reset").addEventListener("click", () => {
  clearInterval(timerHandle);
  timerHandle = null;
  secondsLeft = 25 * 60;
  toggleBtn.textContent = "Start 25m";
  renderTimer();
});

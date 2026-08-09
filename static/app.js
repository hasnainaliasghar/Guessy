// ── Game State ────────────────────────────────────────────────────────────────
let sessionId      = null;
let currentFeature = '';
let questionCount  = 1;
let totalQuestions = 20;
let isPrelimGuess  = false;   // true while waiting for player to confirm mid-game guess

// ── DOM References ────────────────────────────────────────────────────────────
const screens = {
    start:    document.getElementById('start-screen'),
    question: document.getElementById('question-screen'),
    guess:    document.getElementById('guess-screen'),
    end:      document.getElementById('end-screen')
};

const buttons = {
    start:     document.getElementById('btn-start'),
    yes:       document.getElementById('btn-yes'),
    maybe:     document.getElementById('btn-maybe'),
    no:        document.getElementById('btn-no'),
    correct:   document.getElementById('btn-correct'),
    incorrect: document.getElementById('btn-incorrect'),
    restart:   document.getElementById('btn-restart')
};

const elements = {
    progressFill:    document.getElementById('progress-fill'),
    questionCounter: document.getElementById('question-counter'),
    questionText:    document.getElementById('question-text'),
    characterName:   document.getElementById('character-name')
};

const SUCCESS_EMOJIS = ['🎉', '🥳', '😎', '🧙‍♂️', '🧠', '👑'];

// ── Helpers ───────────────────────────────────────────────────────────────────
function showScreen(key) {
    Object.values(screens).forEach(s => s && s.classList.remove('active'));
    if (screens[key]) screens[key].classList.add('active');
}

function setAnswerButtonsDisabled(disabled) {
    buttons.yes.disabled   = disabled;
    buttons.maybe.disabled = disabled;
    buttons.no.disabled    = disabled;
}

function updateProgress(count, total) {
    questionCount  = count;
    totalQuestions = total;
    const pct = Math.min(((count - 1) / total) * 100, 98);
    elements.progressFill.style.width            = `${pct}%`;
    elements.questionCounter.textContent = `Question ${count} of ${total}`;
}

function fadeQuestion(text) {
    elements.questionText.style.opacity = '0';
    setTimeout(() => {
        elements.questionText.textContent  = text;
        elements.questionText.style.opacity = '1';
    }, 150);
}

function showGuessScreen(guess, preliminary) {
    // Set emoji
    const emoji = SUCCESS_EMOJIS[Math.floor(Math.random() * SUCCESS_EMOJIS.length)];
    const av = document.getElementById('guess-avatar');
    if (av) av.textContent = emoji;

    elements.characterName.textContent = guess;

    if (preliminary) {
        // Mid-game guess — different button labels
        isPrelimGuess = true;
        buttons.correct.textContent   = "Yes, that's right! 🎉";
        buttons.incorrect.textContent = "Nope, keep trying! 🔮";
        document.getElementById('guess-heading').textContent =
            "I think I know... is it";
    } else {
        // Final guess
        isPrelimGuess = false;
        buttons.correct.textContent   = "You got it! 🎉";
        buttons.incorrect.textContent = "That's wrong! 🔄";
        document.getElementById('guess-heading').textContent =
            "I know! You are thinking of...";
        elements.progressFill.style.width = '100%';
    }

    showScreen('guess');
}

// ── Start Game ────────────────────────────────────────────────────────────────
async function startGame() {
    // Fix: always re-enable answer buttons before a new game
    setAnswerButtonsDisabled(false);
    isPrelimGuess = false;

    // Reset progress bar
    elements.progressFill.style.width   = '0%';
    elements.questionCounter.textContent = 'Question 1 of 20';

    try {
        const res  = await fetch('/start');
        if (!res.ok) throw new Error('Server error on /start');
        const data = await res.json();

        sessionId      = data.session_id;
        currentFeature = data.feature;

        elements.questionText.textContent = data.question_text;
        updateProgress(data.question_count, data.total_questions);
        showScreen('question');
    } catch (err) {
        console.error(err);
        alert('Could not start the game. Is the Flask server running?');
    }
}

// ── Submit Answer (Yes / Hmm / Nope) ─────────────────────────────────────────
async function submitAnswer(answer) {
    setAnswerButtonsDisabled(true);
    try {
        const res = await fetch('/answer', {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: sessionId,
                answer:     answer,
                feature:    currentFeature
            })
        });

        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.error || 'Server error');
        }

        const data = await res.json();
        handleResponse(data);
    } catch (err) {
        console.error(err);
        alert(`Error: ${err.message}`);
        setAnswerButtonsDisabled(false);
    }
}

// ── Confirm / Deny Preliminary Guess ─────────────────────────────────────────
async function sendPreliminaryResponse(response) {
    // Disable both guess-screen buttons while waiting
    buttons.correct.disabled   = true;
    buttons.incorrect.disabled = true;

    try {
        const res = await fetch('/answer', {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id:           sessionId,
                preliminary_response: response   // "correct" | "incorrect"
            })
        });

        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.error || 'Server error');
        }

        const data = await res.json();
        handleResponse(data);
    } catch (err) {
        console.error(err);
        alert(`Error: ${err.message}`);
    } finally {
        buttons.correct.disabled   = false;
        buttons.incorrect.disabled = false;
    }
}

// ── Unified Response Handler ──────────────────────────────────────────────────
function handleResponse(data) {
    if (data.done) {
        // Final guess — always show final guess screen (not preliminary)
        showGuessScreen(data.guess, false);
        return;
    }

    if (data.preliminary_guess) {
        // Mid-game guess reveal
        showGuessScreen(data.guess, true);
        updateProgress(data.question_count, data.total_questions);
        return;
    }

    // Normal next question
    currentFeature = data.feature;
    fadeQuestion(data.question_text);
    updateProgress(data.question_count, data.total_questions);
    setAnswerButtonsDisabled(false);
}

// ── Event Listeners ───────────────────────────────────────────────────────────
buttons.start.addEventListener('click', startGame);

buttons.yes.addEventListener('click',   () => submitAnswer('yes'));
buttons.maybe.addEventListener('click', () => submitAnswer('maybe'));
buttons.no.addEventListener('click',    () => submitAnswer('no'));

// Guess screen buttons — behaviour depends on whether it's a mid-game guess
buttons.correct.addEventListener('click', () => {
    if (isPrelimGuess) {
        sendPreliminaryResponse('correct');
    } else {
        // Final guess was correct — show success end screen
        document.getElementById('end-heading').textContent = 'Awesome!';
        document.getElementById('end-text').textContent    =
            "I knew I could read your mind! Let's play another round.";
        document.getElementById('end-avatar-emoji').textContent = '🎉';
        showScreen('end');
    }
});

buttons.incorrect.addEventListener('click', () => {
    if (isPrelimGuess) {
        // Continue asking questions
        isPrelimGuess = false;
        showScreen('question');
        setAnswerButtonsDisabled(false);
        sendPreliminaryResponse('incorrect');
    } else {
        // Final guess was wrong — show failure end screen
        document.getElementById('end-heading').textContent = 'Oops!';
        document.getElementById('end-text').textContent    =
            "Hmm, the connection was fuzzy this time. Let's try again!";
        document.getElementById('end-avatar-emoji').textContent = '🔮';
        showScreen('end');
    }
});

buttons.restart.addEventListener('click', startGame);

// Enable CSS fade transition on question text
elements.questionText.style.transition = 'opacity 0.15s ease-in-out';

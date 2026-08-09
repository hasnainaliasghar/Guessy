from flask import Flask, request, jsonify
import pickle
import json
import random
import uuid

app = Flask(__name__, static_folder="static", static_url_path="")

with open("guessmind_model.pkl", "rb") as f:
    saved = pickle.load(f)
model    = saved["model"]
features = saved["features"]
tree     = model.tree_

with open("data/characters_data.json", "r") as f:
    character_data = json.load(f)["characters"]

TOTAL_TARGET_QUESTIONS = 20

QUESTION_MAP = {
    "Real":         "Are they a real-life person?",
    "Male":         "Are they male?",
    "Animated":     "Are they animated or cartoon?",
    "Superhero":    "Are they a superhero?",
    "Villain":      "Are they a villain?",
    "Magic":        "Do they use magic or have magical powers?",
    "Marvel":       "Are they from the Marvel Universe?",
    "DC":           "Are they from the DC Universe?",
    "Has_Powers":   "Do they have special powers or abilities?",
    "Wears_Mask":   "Do they wear a mask?",
    "Has_Weapon":   "Do they use or carry a weapon?",
    "Non_Human":    "Are they human?",
    "Team_Member":  "Are they part of a team (like Avengers, Justice League, etc.)?",
    "Royalty":      "Are they royalty (king, queen, prince, princess, etc.)?",
    "Athlete":      "Are they a professional athlete?",
    "Scientist":    "Are they a scientist or inventor?",
    "Musician":     "Are they a musician or singer?",
    "Actor":        "Are they an actor or actress?",
    "Video_Game":   "Are they originally from a video game?",
    "Anime":        "Are they from an anime or manga?",
    "Child":        "Are they a child or kid?",
    "Wizard_Witch": "Are they a wizard or witch?",
    "Space":        "Are they from space or another planet?",
    "Historical":   "Are they a historical figure?",
    "Comedic":      "Are they known for being funny or comedic?",
    "American":     "Are they American?",
    "Left_Footed":  "Are they left-footed?"
}

# In-memory sessions  {session_id -> session_dict}
game_sessions = {}


def get_feature_at(node_id):
    if tree.feature[node_id] == -2:
        return None
    return features[tree.feature[node_id]]


def get_guess_at(node_id):
    return model.classes_[tree.value[node_id].argmax()]


def find_best_character(answers, exclude=None):
    """Find the character in dataset that best matches the answered features.
    Enforces strict matching for core attributes like Male, Real, and Animated."""
    if exclude is None:
        exclude = []
    best_char = None
    best_score = -999999

    for name, attrs in character_data.items():
        if name in exclude:
            continue

        # Core filters: mismatch here completely eliminates the character
        violated = False
        for core_feat in ["Male", "Real", "Animated"]:
            if core_feat in answers:
                user_val = answers[core_feat]
                char_val = attrs.get(core_feat, 0)
                if (user_val == 1.0 and char_val == 0.0) or (user_val == 0.0 and char_val == 1.0):
                    violated = True
                    break
        if violated:
            continue

        score = 0
        for feat, user_val in answers.items():
            char_val = attrs.get(feat, 0)
            # If user answered Yes/No and it aligns with character's true data
            if abs(user_val - char_val) < 0.1:
                score += 5
            # If user's answer is completely opposite to character's true data
            elif (user_val == 1.0 and char_val == 0.0) or (user_val == 0.0 and char_val == 1.0):
                score -= 100  # Massive penalty for contradictions
            else:
                score += 1

        if score > best_score:
            best_score = score
            best_char = name

    return best_char if best_char else "Hermione Granger"



def pick_verification_feature(guess, asked):
    """Return a random unasked feature; prefer the character's own traits."""
    char_feats = character_data.get(guess, {})
    pool = [f for f in char_feats if f not in asked and f in QUESTION_MAP]
    if not pool:
        pool = [f for f in QUESTION_MAP if f not in asked]
    return random.choice(pool) if pool else None


@app.route("/")
def index():
    return app.send_static_file("index.html")


@app.route("/start", methods=["GET"])
def start():
    sid = str(uuid.uuid4())

    # Always ask "Male" (gender) as the very first question
    game_sessions[sid] = {
        "node_id":           0,
        "asked":             ["Male"],
        "pre_answers":       {},
        "incorrect_guesses": [],
        "phase":             "pre_question",
        "guess":             None,
        "question_count":    1
    }

    return jsonify({
        "session_id":      sid,
        "feature":         "Male",
        "question_text":   QUESTION_MAP["Male"],
        "total_questions": TOTAL_TARGET_QUESTIONS,
        "question_count":  1
    })


@app.route("/answer", methods=["POST"])
def answer():
    data = request.json
    sid  = data.get("session_id")

    if not sid or sid not in game_sessions:
        return jsonify({"error": "Session not found. Please refresh and start again."}), 400

    sess    = game_sessions[sid]
    asked   = sess["asked"]
    q_count = sess["question_count"]
    phase   = sess["phase"]

    # ── Auto-save any standard answer values sent in the request ─────
    feature    = data.get("feature")
    answer_val = data.get("answer")
    if feature and answer_val:
        val = {"yes": 0.0, "no": 1.0}.get(answer_val, 0.5) if feature == "Non_Human" \
            else {"yes": 1.0, "no": 0.0}.get(answer_val, 0.5)
        sess["pre_answers"][feature] = val
        if feature not in asked:
            asked.append(feature)

    # ── PRE-QUESTION phase: process forced gender and traverse tree ──
    if phase == "pre_question":
        sess["phase"] = "tree"
        node_id = sess["node_id"]   # = 0
        while True:
            feat = get_feature_at(node_id)

            if feat is None:
                # Leaf hit
                guess = find_best_character(sess["pre_answers"], exclude=sess["incorrect_guesses"])
                sess["guess"]   = guess
                sess["node_id"] = int(node_id)
                if q_count >= TOTAL_TARGET_QUESTIONS:
                    del game_sessions[sid]
                    return jsonify({"done": True, "guess": guess})
                sess["phase"] = "pending_confirm"
                return jsonify({
                    "done":              False,
                    "preliminary_guess": True,
                    "session_id":        sid,
                    "guess":             guess,
                    "question_count":    q_count,
                    "total_questions":   TOTAL_TARGET_QUESTIONS
                })

            if feat in sess["pre_answers"]:
                # Auto-navigate using stored answer
                auto_val  = sess["pre_answers"][feat]
                threshold = tree.threshold[node_id]
                node_id   = tree.children_left[node_id] if auto_val <= threshold \
                            else tree.children_right[node_id]
                sess["node_id"] = int(node_id)
                if feat not in asked:
                    asked.append(feat)
            else:
                # Next unanswered question
                if feat not in asked:
                    asked.append(feat)
                sess["node_id"]        = int(node_id)
                sess["question_count"] += 1
                return jsonify({
                    "done":            False,
                    "session_id":      sid,
                    "feature":         feat,
                    "question_text":   QUESTION_MAP.get(feat, f"Is it {feat}?"),
                    "total_questions": TOTAL_TARGET_QUESTIONS,
                    "question_count":  sess["question_count"]
                })

    # ── pending_confirm phase: confirm preliminary guess ─────────────
    if phase == "pending_confirm":
        guess    = sess["guess"]
        response = data.get("preliminary_response")

        if response == "correct":
            del game_sessions[sid]
            return jsonify({"done": True, "guess": guess})

        # Wrong guess: add to incorrect list and dynamically pick next best
        sess["incorrect_guesses"].append(guess)
        sess["phase"] = "verification"

        # Update candidate guess based on new match
        new_guess = find_best_character(sess["pre_answers"], exclude=sess["incorrect_guesses"])
        sess["guess"] = new_guess

        if q_count >= TOTAL_TARGET_QUESTIONS:
            del game_sessions[sid]
            return jsonify({"done": True, "guess": new_guess})

        feat = pick_verification_feature(new_guess, asked)
        if feat is None:
            del game_sessions[sid]
            return jsonify({"done": True, "guess": new_guess})

        asked.append(feat)
        sess["question_count"] += 1
        return jsonify({
            "done":           False,
            "session_id":     sid,
            "feature":        feat,
            "question_text":  QUESTION_MAP.get(feat, f"Is it {feat}?"),
            "total_questions": TOTAL_TARGET_QUESTIONS,
            "question_count": sess["question_count"]
        })

    # ── verification phase: refine dynamic guess with answers ─────────
    if phase == "verification":
        # Recalculate best guess with new answers
        guess = find_best_character(sess["pre_answers"], exclude=sess["incorrect_guesses"])
        sess["guess"] = guess

        if q_count >= TOTAL_TARGET_QUESTIONS:
            del game_sessions[sid]
            return jsonify({"done": True, "guess": guess})

        feat = pick_verification_feature(guess, asked)
        if feat is None:
            del game_sessions[sid]
            return jsonify({"done": True, "guess": guess})

        asked.append(feat)
        sess["question_count"] += 1
        return jsonify({
            "done":           False,
            "session_id":     sid,
            "feature":        feat,
            "question_text":  QUESTION_MAP.get(feat, f"Is it {feat}?"),
            "total_questions": TOTAL_TARGET_QUESTIONS,
            "question_count": sess["question_count"]
        })

    # ── tree traversal phase ──
    # Advance using the stored answer we saved at the top
    node_id   = sess["node_id"]
    val       = sess["pre_answers"][feature]
    threshold = tree.threshold[node_id]
    next_node = tree.children_left[node_id] if val <= threshold \
                else tree.children_right[node_id]

    pre_answers = sess["pre_answers"]

    # Auto-skip pre-answered nodes
    while True:
        next_feat = get_feature_at(next_node)

        if next_feat is None:
            guess = find_best_character(pre_answers, exclude=sess["incorrect_guesses"])
            sess["guess"]   = guess
            sess["node_id"] = int(next_node)

            if q_count >= TOTAL_TARGET_QUESTIONS:
                del game_sessions[sid]
                return jsonify({"done": True, "guess": guess})

            sess["phase"] = "pending_confirm"
            return jsonify({
                "done":              False,
                "preliminary_guess": True,
                "session_id":        sid,
                "guess":             guess,
                "question_count":    q_count,
                "total_questions":   TOTAL_TARGET_QUESTIONS
            })

        if next_feat in pre_answers:
            auto_val  = pre_answers[next_feat]
            threshold = tree.threshold[int(next_node)]
            next_node = tree.children_left[int(next_node)] if auto_val <= threshold \
                        else tree.children_right[int(next_node)]
            if next_feat not in asked:
                asked.append(next_feat)
            continue

        break

    sess["node_id"] = int(next_node)
    if next_feat not in asked:
        asked.append(next_feat)
    sess["question_count"] += 1

    return jsonify({
        "done":           False,
        "session_id":     sid,
        "feature":        next_feat,
        "question_text":  QUESTION_MAP.get(next_feat, f"Is it {next_feat}?"),
        "total_questions": TOTAL_TARGET_QUESTIONS,
        "question_count": sess["question_count"]
    })


if __name__ == "__main__":
    app.run(debug=True)
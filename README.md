# 🔮 Guessy — Machine Learning Mind Reader

Guessy is a premium, interactive web application that reads your mind to guess the character you are thinking of. It combines a **Machine Learning Decision Tree Classifier** with a **Self-Correcting Matching Engine** to provide an incredibly accurate and responsive guessing experience, styled with a modern, bubbly glassmorphic UI.

![Guessy Gameplay](https://img.shields.io/badge/Aesthetics-Glassmorphism-ff7eb9?style=for-the-badge)
![ML Algorithm](https://img.shields.io/badge/Algorithm-Decision_Tree_&_Cosine_Scoring-7a70ff?style=for-the-badge)
![Tech Stack](https://img.shields.io/badge/Tech_Stack-Flask_|_JS_|_CSS-00f2fe?style=for-the-badge)

![Guessy Screenshot](./assets/screenshot.png)

---

## ✨ Features

- **Forced Gender-First Optimization:** The game always starts by asking "Are they male?". This provides an immediate, massive division of the search space which makes the subsequent questions feel highly targeted.
- **Decision Tree Traversal:** The initial 7-12 questions navigate a machine learning decision tree trained on a custom characters dataset to find the most probable candidate character leaf.
- **20-Question Verification & Refinement:** Once the tree reaches a candidate leaf, the game transitions into a verification phase, asking up to 20 questions total using remaining unasked attributes to guarantee confidence.
- **Self-Correcting Matching Engine:** If the tree traversal makes an error or a leaf contradicts hard demographic filters (e.g. guessing Harry Potter when the user answered Female), the backend automatically overrides the tree and matches the user's answers against the dataset to find the next best matching character (like Hermione Granger).
- **Vibrant Pastel Aesthetics:** Styled with smooth CSS gradients, micro-animations, glassmorphic cards, and responsive layouts.
- **Incorrect Guess Memory:** If a mid-game guess is wrong, the engine blacklists it and dynamically recalculates the next best guess.

---

## 📂 Project Structure

```bash
GuessMInd/
├── assets/
│   └── screenshot.png        # App screenshot used in this README
├── data/
│   └── characters_data.json  # Dataset with 68 characters & 30 binary attributes
├── static/
│   ├── index.html            # Game screen layout and structure
│   ├── style.css             # Glassmorphism, animations & colors
│   └── app.js                # State machine & server fetch controller
├── main.py                   # Flask server, session controller & matching logic
├── guessmind_model.pkl       # Serialized Sklearn Decision Tree Model
├── training.ipynb            # Jupyter Notebook used to train the ML model
└── .gitignore                # File exclusions for git commits
```

---

## 🚀 Getting Started

### Prerequisites
Make sure you have Python 3.8+ installed.

### 1. Install Dependencies
```bash
pip install flask scikit-learn
```

### 2. Run the Application
Start the Flask development server:
```bash
python main.py
```

### 3. Open the Game
Visit **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your browser to start playing!

---

## 🧠 Core Architecture

### Phase 1: Tree Traversal
The game starts at the root of the decision tree model. As you answer "Yes" or "No", the Flask server guides you left or right down the decision nodes. If you answer "Maybe", it navigates both paths with a neutral value (`0.5`).

### Phase 2: Preliminary Guess
When a leaf node is reached, the backend calculates the best character match based on all collected answers. It shows this guess on the screen.
- If it is **correct**, the game ends in victory!
- If it is **incorrect**, the character is blacklisted and the game proceeds to Phase 3.

### Phase 3: Verification
The backend picks remaining attributes (preferring features specific to the guessed character, then falling back to general features) and continues asking questions up to a total of **20 questions** to refine the match. At question 20, the final calculated character is revealed.

---

## 📈 Model Training
The decision tree was built and serialized using [training.ipynb](file:///c:/Users/hasnain%20ali/Desktop/GuessMInd/training.ipynb).
- It processes the data in `data/characters_data.json`
- Splits the dataset using Gini impurity
- Saves the trained model into `guessmind_model.pkl`

If you add characters or features to `characters_data.json`, simply rerun the training notebook to compile a new `.pkl` model. The Flask backend will dynamically adapt to the new tree splits and threshold values!
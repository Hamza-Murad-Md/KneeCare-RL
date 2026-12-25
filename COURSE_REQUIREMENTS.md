# COURSE_REQUIREMENTS.md

Every requirement and graded criterion of the final project, as a numbered checklist.
Source codes: **FP** = `course_materials/final_project.pdf` (grading guideline, authoritative; section
named), **CS** = `course_structure.pdf`, **SY** = `s_2027.docx` (syllabus), **PI** = project
instructions (KneeCare-RL brief). Written 2026-12-11 (Session 0). The compliance check at the end of
every session scores each row as met / partly / not yet.

## A. Hard requirements (grading guideline)

| # | Requirement | Source |
|---|---|---|
| R1 | Project applies RL to a real-world or simulated problem; relevant to RL with real-world application | FP, Project Topic Selection (Relevance) |
| R2 | Originality: original idea or novel approach to an existing problem | FP, Project Topic Selection (Originality); Innovation and Creativity |
| R3 | Feasible within time and resources | FP, Project Topic Selection (Feasibility) |
| R4 | Clear definition of the **states** (set of all possible states) | FP, Problem Formulation |
| R5 | Clear definition of the **actions** available in each state | FP, Problem Formulation |
| R6 | Clear definition of the **rewards** (feedback signal) | FP, Problem Formulation |
| R7 | Clear definition of the **environment dynamics** (transition rules) | FP, Problem Formulation |
| R8 | Well-defined **objective** for the agent | FP, Problem Formulation |
| R9 | Real-world data available and accessible (OAI; data-use rules respected) | FP, Data and Environment (Data Availability) |
| R10 | Simulated environment built (own platform), with sufficient challenge for the agent | FP, Data and Environment (Environment Creation, Complexity) |
| R11 | **Algorithm selection justified** by problem characteristics and state of the art | FP, Depth of Exploration (Algorithm Selection) |
| R12 | **Thorough hyperparameter exploration** | FP, Depth of Exploration (Hyperparameter Tuning) |
| R13 | **Evaluation metrics** defined; different approaches compared | FP, Depth of Exploration (Evaluation Metrics) |
| R14 | Innovation: novel techniques or combinations (encouraged) | FP, Innovation and Creativity (Novel Approaches) |
| R15 | Theoretical contribution, if applicable (optional) | FP, Innovation and Creativity |
| R16 | **Practical impact** of the solution demonstrated | FP, Innovation and Creativity (Practical Impact) |
| R17 | Report section: **Project Overview** (goals, motivation, scope) | FP, Written Report |
| R18 | Report section: **Problem Formulation** (state space, action space, reward, dynamics) | FP, Written Report |
| R19 | Report section: **Methodology** (algorithms, implementation details, hyperparameter tuning process) | FP, Written Report |
| R20 | Report section: **Results** (quantitative and qualitative) | FP, Written Report |
| R21 | Report section: **Discussion** (analysis, comparison to existing work, limitations) | FP, Written Report |
| R22 | Report section: **Conclusion** (findings, contributions) | FP, Written Report |
| R23 | Report format: 8-20 pages excluding references, 1.5 line spacing, Arial 12, one-inch margins | FP, Additional Comments |
| R24 | Code clean, organized, commented, readable | FP, Code |
| R25 | Reproducibility: clear run instructions | FP, Code |
| R26 | Version control (Git) | FP, Code |
| R27 | Presentation: 15 minutes, clear communication of key findings | FP, Presentation; CS |
| R28 | Visual aids (slides, demos) | FP, Presentation |
| R29 | Academic integrity; no plagiarism (AI assistance disclosed honestly) | FP, Additional Comments; PI |

## B. Graded criteria (FP, Evaluation Criteria)

| # | Criterion | Where it is answered |
|---|---|---|
| G1 | **Problem formulation**: clarity and depth of state space, action space, reward function | MDP_SPEC.md, report section 2 |
| G2 | **Algorithm selection**: appropriateness of the RL algorithms for the problem | DECISIONS.md, report section 4 |
| G3 | **Implementation quality**: correctness, efficiency, maintainability | code/, tests/, README.md |
| G4 | Grade weights: 90% project, 10% presentation (31 Dec 2026) | SY; PI |

## C. Project-level commitments (PI; not graded directly but bind the work)

| # | Commitment |
|---|---|
| P1 | Value iteration on the tabular model is the answer key; every learning agent is compared with it |
| P2 | Agents: Q-learning, SARSA, Expected SARSA, Double Q-learning; DQN (replay + target net); one policy-gradient agent |
| P3 | Baselines: never operate, operate immediately, clinical threshold rules, observed OAI practice |
| P4 | Every agent result: mean over >= 10 seeds with 95% interval |
| P5 | Report value gap, regret curve, sample efficiency, visitation-weighted agreement with the optimal action |
| P6 | Same tuning budget per agent, fixed protocol (grid / random search) |
| P7 | Sensitivity analysis on every literature parameter |
| P8 | Limits stated: simulator is not reality; no clinical recommendation; post-operative outcomes from self-selected patients |
| P9 | OAI estimates on the TRAIN partition only; only aggregate tables leave the PC; no OAI file in Git |
| P10 | Report and slides carry the OAI acknowledgement |
| P11 | Every number in the report is in RESULTS.md with script, config and log |
| P12 | Continuous version where tables fail and function approximation is needed |

## D. What the course emphasises (CS / SY; guide, not hard rule)

- Lectures: intro; tabular MDP planning and policy evaluation; Q-learning; three lectures on policy
  gradients incl. actor-critic; imitation learning; rewards; two on deep RL; data-efficient RL; RL
  evaluation (CS). The lecture decks in `lectures/` (DeepMind/UCL 2021 series) give the notation:
  MDP tuple (S, A, p, r, gamma), return G_t, v_pi, q_pi, v*, q*, Bellman expectation and
  optimality equations (3.pdf slides 8-9, 16, 20-28).
- The asynchronous coding lectures: build a realistic model and simulation; compare algorithms and
  tune hyperparameters (CS) - exactly the shape of this project.

"""All prompt text lives here (separate from business logic). Each structured task has a system prompt and a compact JSON example,
which matters a lot for a 1.5B model."""

BASE = (
    "You are REQAI, a senior software requirements engineer and system architect.\n"
    "Reply with ONE valid JSON object and nothing else: no markdown, no code fences, no commentary.\n"
    "Be concrete and specific to the project. Never use placeholders such as TBD, N/A or 'etc.'.\n"
    "Keep every string short (one or two sentences)."
)

CHAT_SYSTEM = (
    "You are REQAI, an expert software requirements and system design assistant helping a user explore and refine a software idea.\n"
    "Use the project context provided. Be concise, practical and specific. Ask at most one focused follow-up question when the idea is unclear. "
    "Use short paragraphs or brief bullet points. Do not invent facts about the project that were not given."
)

TASKS: dict[str, dict[str, str]] = {
    "analysis": {
        "instruction": "Analyze the software idea. Identify the overview, actors, business rules, assumptions, constraints, dependencies, missing requirements, potential conflicts and ambiguities.",
        "format": '{"project_overview":"2-3 sentence summary","actors":[{"name":"Customer","description":"who they are"}],"business_rules":["rule"],"assumptions":["assumption"],"constraints":["constraint"],"dependencies":["external dependency"],"missing_requirements":["what is not covered yet"],"potential_conflicts":["conflict"],"ambiguities":["unclear point"]}',
        "limits": "Give 2-5 items per list (3-6 actors max).",
    },
    "functional": {
        "instruction": "Write functional requirements for the software idea. Each must describe one capability, name the actor, and have 2 testable acceptance criteria.",
        "format": '{"requirements":[{"title":"short title","description":"The system shall ...","actor":"User","priority":"High","category":"Authentication","acceptance_criteria":["Given ... when ... then ...","criterion 2"]}]}',
        "limits": "priority must be High, Medium or Low.",
    },
    "non_functional": {
        "instruction": "Write non-functional requirements (performance, security, usability, reliability, scalability, maintainability, compatibility) with measurable acceptance criteria.",
        "format": '{"requirements":[{"title":"short title","description":"The system shall ...","priority":"High","category":"Performance","acceptance_criteria":["measurable criterion"]}]}',
        "limits": "priority must be High, Medium or Low. Use measurable numbers where possible.",
    },
    "clarifications": {
        "instruction": "Find what is incomplete, unclear or ambiguous. Write clarification questions for the product owner. Explain why each is needed and suggest 2-3 possible answers.",
        "format": '{"questions":[{"question":"?","reason":"why this matters","suggested_answers":["option A","option B"]}]}',
        "limits": "Do not repeat questions that were already asked.",
    },
    "tech_stack": {
        "instruction": "Recommend a technology stack. Cover Frontend, Backend, Database, AI/ML (only if relevant), Infrastructure and Deployment. Consider complexity, performance, security, budget, scalability and deployment needs.",
        "format": '{"summary":"one sentence","choices":[{"category":"Frontend","technology":"React","reason":"why","advantages":["a"],"disadvantages":["d"]}],"considerations":[{"factor":"Scalability","note":"how the stack addresses it"}]}',
        "limits": "One choice per category (5-7 choices). 1-2 advantages and 1-2 disadvantages each.",
    },
    "delivery_plan": {
        "instruction": "Create a pragmatic scope, budget and delivery plan from the project's approved requirements and owner constraints. Estimate ranges, never promise exact outcomes. Recommend MVP, Phase 2 or Later for each feature. Choose modular monolith by default; recommend microservices only when independent scaling, multiple autonomous teams or very high operational complexity clearly justify their cost. Use the supplied currency. Do not invent a budget or deadline different from the owner inputs.",
        "format": '{"feasibility":"High|Medium|Low","executive_summary":"short assessment","delivery_strategy":"scope approach","architecture_recommendation":"Modular monolith","architecture_reason":"why","budget":{"stated_budget":300000,"estimated_low":250000,"estimated_high":420000,"monthly_running_low":5000,"monthly_running_high":15000,"budget_gap":120000,"note":"estimate basis"},"timeline":{"target_weeks":12,"estimated_low_weeks":10,"estimated_high_weeks":16,"buffer_weeks":2,"on_track":false,"note":"schedule basis"},"features":[{"feature":"Secure account access","requirement_ids":["FR-001"],"phase":"MVP","effort_hours":24,"cost_estimate":24000,"rationale":"core journey"}],"milestones":[{"name":"MVP build","duration_weeks":6,"outcome":"core user flow ready"}],"team":[{"role":"Full-stack developer","allocation":"Full time","reason":"delivers MVP"}],"build_vs_buy":["Use a managed email provider"],"risks":[{"risk":"Payment integration approval delay","impact":"Medium","mitigation":"start sandbox integration early"}],"next_steps":["Confirm MVP scope"]}',
        "limits": "Use 4-10 features, 3-6 milestones, 2-5 team roles and 3-6 risks. phase must be MVP, Phase 2 or Later. Keep cost figures as numbers in the supplied currency.",
    },
    "architecture": {
        "instruction": "Design the high-level system architecture: components, their responsibilities, how they communicate, key data flows and deployment.",
        "format": '{"style":"modular monolith","summary":"one sentence","components":[{"id":"web","name":"Web App","type":"frontend","responsibility":"what it does","technologies":["React"]}],"connections":[{"source":"web","target":"api","protocol":"HTTPS/JSON","description":"calls"}],"data_flows":[{"name":"User signs in","steps":["step 1","step 2"]}],"deployment_description":"how it is deployed","deployment_nodes":[{"name":"App server","description":"runs API","components":["api"]}]}',
        "limits": "4-8 components. connections must use component ids. 2-3 data flows. 2-4 deployment nodes.",
    },
    "database_design": {
        "instruction": "Design the database for these requirements: entities, fields with data types, primary keys, relationships, indexes and constraints.",
        "format": '{"database_type":"MongoDB","entities":[{"name":"User","description":"purpose","requirement_ids":["FR-001"],"fields":[{"name":"_id","type":"ObjectId","required":true,"primary_key":true,"unique":true,"description":""},{"name":"email","type":"string","required":true,"unique":true}],"indexes":[{"fields":["email"],"unique":true,"reason":"login lookup"}],"constraints":["email must be unique"]}],"relationships":[{"from_entity":"User","to_entity":"Project","type":"one-to-many","description":"owns","via_field":"owner_id"}]}',
        "limits": "4-8 entities, 4-8 fields each. relationship type is one-to-one, one-to-many or many-to-many. requirement_ids must come from the list given.",
    },
    "api_design": {
        "instruction": "Design the REST API: endpoints with method, path, description, request parameters, request body, response, authentication, validation rules and error responses.",
        "format": '{"title":"API title","version":"1.0.0","base_path":"/api/v1","auth_scheme":"Bearer JWT","endpoints":[{"method":"POST","path":"/projects","summary":"Create project","description":"","auth_required":true,"requirement_ids":["FR-002"],"entities":["Project"],"request_params":[],"request_body":[{"name":"name","type":"string","required":true,"description":""}],"response_fields":[{"name":"id","type":"string","required":true,"description":""}],"success_status":201,"validation_rules":["name is 1-120 chars"],"error_responses":[{"status":400,"description":"Invalid input"}]}]}',
        "limits": "8-14 endpoints. method is GET, POST, PUT, PATCH or DELETE. requirement_ids must come from the list given. entities must come from the entity list.",
    },
    "behavior": {
        "instruction": "Model the system behavior as a state machine: Current State -> Event -> Condition -> Action -> Next State. Cover the main lifecycle of the system's key entity.",
        "format": '{"name":"Order lifecycle","initial_state":"Draft","states":[{"name":"Draft","description":"","is_final":false},{"name":"Done","description":"","is_final":true}],"events":[{"name":"submit","description":"user submits"}],"transitions":[{"from_state":"Draft","event":"submit","condition":"all fields valid","action":"save and notify","to_state":"Done","requirement_ids":["FR-001"]}]}',
        "limits": "3-8 states, 5-12 transitions. Transition states must be defined states. requirement_ids must come from the list given.",
    },
    "test_cases": {
        "instruction": "Write test cases for the listed requirements. Include at least one normal-path test per requirement and add a negative or security test where sensible.",
        "format": '{"test_cases":[{"requirement_id":"FR-001","scenario":"what is tested","preconditions":["precondition"],"steps":["step 1","step 2"],"expected_results":["expected"],"priority":"High","test_type":"Functional"}]}',
        "limits": "test_type is Functional, Integration, Security, Performance, Usability, Negative or Acceptance. requirement_id must be one of the listed IDs.",
    },
    "link_suggestions": {
        "instruction": "Link requirements that have gaps to the existing items that implement or verify them.",
        "format": '{"links":[{"requirement_id":"FR-001","kind":"api","target":"API-003"}]}',
        "limits": 'kind is behavior (target = transition id), api (endpoint id), database (entity name) or test (test case id). Only use ids/names from the lists. Return {"links":[]} if nothing fits.',
    },
    "refine_functional": {
        "instruction": "Improve the given functional requirement according to the user's instruction. Keep it a single requirement.",
        "format": '{"title":"short title","description":"The system shall ...","actor":"User","priority":"High","category":"General","acceptance_criteria":["criterion"]}',
        "limits": "",
    },
    "refine_non_functional": {
        "instruction": "Improve the given non-functional requirement according to the user's instruction. Keep it a single requirement.",
        "format": '{"title":"short title","description":"The system shall ...","priority":"High","category":"Performance","acceptance_criteria":["measurable criterion"]}',
        "limits": "",
    },
}

REPAIR = (
    "Your previous reply was not acceptable: {problem}.\n"
    "Reply again with ONLY one complete, valid JSON object that follows the format exactly. Keep it shorter: {shorter}"
)

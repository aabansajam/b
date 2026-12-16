#====================================================================================================
# START - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================

# THIS SECTION CONTAINS CRITICAL TESTING INSTRUCTIONS FOR BOTH AGENTS
# BOTH MAIN_AGENT AND TESTING_AGENT MUST PRESERVE THIS ENTIRE BLOCK

# Communication Protocol:
# If the \`testing_agent\` is available, main agent should delegate all testing tasks to it.
#
# You have access to a file called \`test_result.md\`. This file contains the complete testing state
# and history, and is the primary means of communication between main and the testing agent.
#
# Main and testing agents must follow this exact format to maintain testing data.
#
## user_problem_statement: {problem_statement}
## backend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.py"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## frontend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.js"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## metadata:
##   created_by: "main_agent"
##   version: "1.0"
##   test_sequence: 0
##   run_ui: false
##
## test_plan:
##   current_focus:
##     - "Task name 1"
##     - "Task name 2"
##   stuck_tasks:
##     - "Task name with persistent issues"
##   test_all: false
##   test_priority: "high_first"  # or "sequential" or "stuck_first"
##
## agent_communication:
##     -agent: "main"  # or "testing" or "user"
##     -message: "Communication message between main and testing agent"
#
# Protocol Guidelines for Main agent
#
# 1. Update Test Result File Before Testing:
#    - Main agent must always update the \`test_result.md\` file before calling the testing agent
#    - Add implementation details to the status_history
#    - Set \`needs_retesting\` to true for tasks that need testing
#    - Update the \`test_plan\` section to guide testing priorities
#    - Add a message to \`agent_communication\` explaining what you've done
#
# 2. Incorporate User Feedback:
#    - When a user provides feedback that something is or isn't working, add this information to the relevant task's status_history
#    - Update the working status based on user feedback
#    - If user reports issue with the app, add it to the relevant task's status_history
#
# 3. Track Stuck Tasks:
#    - Monitor stuck_count and keep it until an independent test confirms the fix
#
# 4. Provide Context to Testing Agent:
#    - Include configuration, auth, expected results, and edge cases
#
#====================================================================================================
# END - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================

#====================================================================================================
# Testing Data - Main Agent and testing sub agent both should log testing data below this section
#====================================================================================================

user_problem_statement: "Build a functional Indian equity research and financial modelling terminal; do not invent data; verify app/backend/database, modelling calculations, integrations and deployment."
backend:
  - task: "Provider-independent ratios, WACC, DCF, sensitivity and linked three-statement calculation engine"
    implemented: true
    working: "NA"
    file: "backend/finance_engine.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Implemented with 9 unit tests in backend/test_finance_engine.py. An earlier local copy passed 9 tests; exact latest branch revision is awaiting CI verification."
  - task: "Financial calculation API routes"
    implemented: true
    working: "NA"
    file: "backend/finance_routes.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Added routes for ratios, three-statement projections, WACC, DCF, sensitivity, multiples, provider status and provider-backed company data. API contract and server integration require runtime testing."
  - task: "Yahoo Finance unofficial price/history adapter with no synthetic fallbacks"
    implemented: true
    working: "NA"
    file: "backend/market.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Replaced generated quote and price-series fallbacks with null quote fields and empty history when the provider fails. Live request path needs runtime verification."
  - task: "FMP NSE/BSE financial statement adapter"
    implemented: true
    working: "NA"
    file: "backend/providers/fmp.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Server-side API adapter resolves listings by exchange and retrieves annual/quarterly financial statements. No FMP key/plan is configured, so only syntax/logic tests can be run until credentials are supplied."
  - task: "Company profile and statement retrieval"
    implemented: true
    working: "NA"
    file: "backend/financial_data.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Best-effort yfinance path and optional FMP path return source, timestamp, provider period labels and explicit currency/scope limitations. External provider coverage not tested."
  - task: "API server route wiring and health checks"
    implemented: true
    working: "NA"
    file: "backend/server.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Integrated finance router, made Mongo optional, and added /api/health with database connectivity state. Full FastAPI startup test pending."
  - task: "Evidence-backed AI company research"
    implemented: false
    working: "NA"
    file: "backend/analysis.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Legacy buy/sell commentary was disabled; only a transparent unavailable message remains until document retrieval, source citations and an authorised LLM key are available."
  - task: "Authentication, persistent watchlists and user paper portfolios"
    implemented: false
    working: "NA"
    file: "backend/server.py"
    stuck_count: 0
    priority: "medium"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Mongo connection is optional but no auth, user data schema or persistence routes are implemented. Old hardcoded public holdings and mutual-fund fixtures are no longer served."
frontend:
  - task: "Company research profile and annual/quarterly financial statement view"
    implemented: true
    working: "NA"
    file: "frontend/src/pages/StockDetail.jsx"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Added provider provenance, fetched-at time, profile/statement tables and unavailable states. Browser build and API integration pending."
  - task: "Interactive DCF and three-statement modelling workspace"
    implemented: true
    working: "NA"
    file: "frontend/src/pages/ValuationWorkspace.jsx"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Added editable manual-assumption forms connected to finance APIs. No reported company data is auto-filled; currency and share-count scale must be kept consistent."
  - task: "Market data status and dashboard integrity labels"
    implemented: true
    working: "NA"
    file: "frontend/src/components/Layout.jsx"
    stuck_count: 0
    priority: "high"
    needs_retesting: true
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Removed false LIVE and 15-minute-delay labels. Dashboard source timestamps, browser rendering and edge cases need verification."
metadata:
  created_by: "main_agent"
  version: "1.0"
  test_sequence: 1
  run_ui: false
test_plan:
  current_focus:
    - "Run backend finance engine unit tests and compile all backend modules"
    - "Run frontend dependency installation and production build"
    - "Verify FastAPI startup and /api/health and /api/valuation endpoints"
    - "Verify FMP/Yahoo provider failure states and data provenance"
  stuck_tasks:
    - "Replit app creation is blocked by requires_active_subscription; no editable Replit app or deployment URL exists"
    - "FMP Indian-equity data requires eligible plan/key; no credential is configured"
  test_all: false
  test_priority: "high_first"
agent_communication:
  - agent: "main"
    message: "No separate testing_agent tool is available in this session. I am preserving test status as unknown until repository CI/runtime checks return. The test plan prioritises calculation, backend API wiring, frontend build, provider failure handling and deployment blockers."

# 💻 SKILL 2: PHASE-V-CODE-GENERATOR
## Generates all production code (4-6 hours)

```
Name: phase-v-code-generator
Type: Code Generation Skill
Speed: 4-6 hours for all services
Output: 6 Python files + requirements

TRIGGERS:
- "Generate Phase V code"
- "Implement all features"
- "Create services code"

WORKFLOW:
1. Parse ADVANCED_FEATURES spec
2. Generate database migrations (SQL)
3. Generate recurring_tasks.py
4. Generate reminders.py
5. Generate tags_service.py
6. Generate search_service.py
7. Generate kafka_publisher.py
8. Generate requirements.txt
9. Create unit test templates
10. Validate all imports

CAPABILITIES:
- FastAPI service generation
- SQLAlchemy ORM models
- Async/await patterns
- Error handling (try-catch)
- Logging integration
- Type hints (100%)
- Docstrings (every function)
- Database integration
- Kafka publisher
- Health check endpoints

SPECIALIZATIONS:
Sub-skill: recurring-task-logic
- Build rrule from pattern
- Calculate next occurrence
- Handle timezones
- Validate date ranges

Sub-skill: reminder-scheduling
- Dapr Jobs API integration
- Timezone conversions
- Retry logic
- Email/push/in_app notifications

Sub-skill: search-filter-sort
- Full-text search (ILIKE)
- Complex WHERE clauses
- Pagination logic
- Caching strategy

TOOLS USED:
- Claude Code (code generation)
- Python linter (pylint)
- Type checker (mypy)
- SQL formatter
- Import optimizer

SUCCESS CRITERIA:
✓ All 6 files generated
✓ All imports valid
✓ All functions typed
✓ All functions documented
✓ No syntax errors
✓ Tests pass locally
✓ Ready for KAFKA AGENT
```

---
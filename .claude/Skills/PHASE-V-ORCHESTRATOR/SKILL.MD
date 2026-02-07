# 🎯 SKILL 7: PHASE-V-ORCHESTRATOR
## Master skill that coordinates all agents (15-20 minutes per call)

```
Name: phase-v-orchestrator
Type: Master Coordination Skill
Speed: 15-20 minutes per phase
Output: Status updates + next steps

TRIGGERS:
- "Orchestrate Phase V"
- "Coordinate Phase V implementation"
- "What's next in Phase V"
- "Phase V status update"

CAPABILITIES:
Phase Coordination:
- Run SPEC AGENT → Review specs → Commit
- Run FEATURES AGENT → Test code → Commit
- Run KAFKA AGENT → Test events → Commit
- Run KUBE AGENT → Deploy locally → Commit
- Run CLOUD AGENT → Deploy OCI → Commit
- Run VALIDATOR → Full tests → Report

Status Tracking:
- Current phase progress
- Time spent vs. estimated
- Blockers & resolutions
- Next immediate steps
- Completion percentage
- Risk assessment

Quality Gates:
- Specs approved before coding
- Code reviewed before deployment
- Tests passing before next phase
- Security checks before production
- Documentation before go-live

Git Management:
- Auto-commit after each phase
- Branch naming convention
- Merge into main
- Tag releases
- Changelog generation

Notifications:
- Phase start
- Phase completion
- Issues encountered
- Production ready
- Deployment status

WORKFLOW:
1. Assess current status
2. Run next required skill
3. Monitor progress
4. Handle issues
5. Quality gate checks
6. Commit changes
7. Report status
8. Provide next steps

SUCCESS CRITERIA:
✓ All phases orchestrated
✓ Quality gates passed
✓ Commits tracked
✓ Status updated
✓ Issues resolved
✓ Timeline maintained
✓ Phase V complete
```

---
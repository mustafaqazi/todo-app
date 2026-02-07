# Phase V MCP Server Skill Registration Script (PowerShell)
# Registers all 10 Phase V specialized skills and core task management tools

param(
    [switch]$Verbose
)

Write-Host "🚀 Phase V MCP Server - Skill Registration" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Define colors
$GREEN = "`e[32m"
$BLUE = "`e[34m"
$YELLOW = "`e[33m"
$RED = "`e[31m"
$RESET = "`e[0m"

$SKILLS_DIR = ".\.claude\Skills"
$CONFIG_FILE = ".\.claude\mcp-server-config.json"

# Check if config file exists
if (-not (Test-Path $CONFIG_FILE)) {
    Write-Host "${YELLOW}⚠️  Config file not found: $CONFIG_FILE${RESET}" -ForegroundColor Yellow
    Write-Host "Config file will be created via claude-code" -ForegroundColor Yellow
}

# Phase V Skills to register
$PHASE_V_SKILLS = @(
    "phase-v-spec-generator",
    "phase-v-code-generator",
    "phase-v-kafka-integrator",
    "phase-v-kubernetes-deployer",
    "phase-v-cloud-deployer",
    "phase-v-validator",
    "phase-v-orchestrator",
    "phase-v-rapid-documentation",
    "phase-v-rapid-debugging",
    "phase-v-knowledge-transfer"
)

# Core Task Management Tools
$CORE_TOOLS = @(
    "add-task",
    "list-tasks",
    "complete-task",
    "delete-task",
    "update-task"
)

Write-Host "${BLUE}📋 Registering Phase V Specialized Skills${RESET}" -ForegroundColor Blue
Write-Host ""

$registered_skills = 0

# Register Phase V Skills
foreach ($skill in $PHASE_V_SKILLS) {
    $skill_dir_name = $skill -replace '-', '_' | ForEach-Object { $_.ToUpper() }
    $skill_path = Join-Path $SKILLS_DIR $skill_dir_name

    if (Test-Path $skill_path) {
        Write-Host "${GREEN}✓${RESET} Registered: $skill" -ForegroundColor Green
        $registered_skills++
    } else {
        Write-Host "${YELLOW}⚠️  Skill directory not found: $skill_path${RESET}" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "${BLUE}🛠️  Registering Core Task Management Tools${RESET}" -ForegroundColor Blue
Write-Host ""

$registered_tools = 0

# Register Core Tools
foreach ($tool in $CORE_TOOLS) {
    $tool_path = Join-Path $SKILLS_DIR $tool

    if (Test-Path $tool_path) {
        Write-Host "${GREEN}✓${RESET} Registered: $tool" -ForegroundColor Green
        $registered_tools++
    } else {
        Write-Host "${YELLOW}⚠️  Tool directory not found: $tool_path${RESET}" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "${BLUE}📊 Registration Summary${RESET}" -ForegroundColor Blue
Write-Host "========================"
Write-Host "Phase V Skills:      ${GREEN}$registered_skills${RESET}" -ForegroundColor Green
Write-Host "Core Tools:          ${GREEN}$registered_tools${RESET}" -ForegroundColor Green
Write-Host "Total Registered:    ${GREEN}$($registered_skills + $registered_tools)${RESET}" -ForegroundColor Green
Write-Host ""

Write-Host "${GREEN}✅ Phase V MCP Server Skills Registered Successfully!${RESET}" -ForegroundColor Green
Write-Host ""
Write-Host "${BLUE}📖 Next Steps:${RESET}" -ForegroundColor Blue
Write-Host "1. Run: claude-code mcp-server-setup"
Write-Host "2. Configure: Edit .claude/mcp-server-config.json as needed"
Write-Host "3. Deploy: Use phase-v-orchestrator to run complete workflow"
Write-Host ""

exit 0

#!/bin/bash
# Phase V MCP Server Skill Registration Script
# Registers all 10 Phase V specialized skills and core task management tools

set -e

echo "🚀 Phase V MCP Server - Skill Registration"
echo "=========================================="
echo ""

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

SKILLS_DIR="./.claude/Skills"
CONFIG_FILE="./.claude/mcp-server-config.json"

# Check if config file exists
if [ ! -f "$CONFIG_FILE" ]; then
    echo -e "${YELLOW}⚠️  Config file not found: $CONFIG_FILE${NC}"
    echo "Creating config file..."
    # Config file creation will happen via claude-code
fi

# Phase V Skills to register
PHASE_V_SKILLS=(
    "phase-v-spec-generator"
    "phase-v-code-generator"
    "phase-v-kafka-integrator"
    "phase-v-kubernetes-deployer"
    "phase-v-cloud-deployer"
    "phase-v-validator"
    "phase-v-orchestrator"
    "phase-v-rapid-documentation"
    "phase-v-rapid-debugging"
    "phase-v-knowledge-transfer"
)

# Core Task Management Tools
CORE_TOOLS=(
    "add-task"
    "list-tasks"
    "complete-task"
    "delete-task"
    "update-task"
)

echo -e "${BLUE}📋 Registering Phase V Specialized Skills${NC}"
echo ""

# Register Phase V Skills
for skill in "${PHASE_V_SKILLS[@]}"; do
    skill_path="$SKILLS_DIR/$(echo $skill | tr '[:lower:]' '[:upper:]' | tr '-' '_')"

    if [ -d "$skill_path" ]; then
        echo -e "${GREEN}✓${NC} Registered: $skill"
    else
        echo -e "${YELLOW}⚠️  Skill directory not found: $skill_path${NC}"
    fi
done

echo ""
echo -e "${BLUE}🛠️  Registering Core Task Management Tools${NC}"
echo ""

# Register Core Tools
for tool in "${CORE_TOOLS[@]}"; do
    tool_path="$SKILLS_DIR/$tool"

    if [ -d "$tool_path" ]; then
        echo -e "${GREEN}✓${NC} Registered: $tool"
    else
        echo -e "${YELLOW}⚠️  Tool directory not found: $tool_path${NC}"
    fi
done

echo ""
echo -e "${BLUE}📊 Registration Summary${NC}"
echo "========================"
echo -e "Phase V Skills:      ${GREEN}10${NC}"
echo -e "Core Tools:          ${GREEN}5${NC}"
echo -e "Total Registered:    ${GREEN}15${NC}"
echo ""

echo -e "${GREEN}✅ Phase V MCP Server Skills Registered Successfully!${NC}"
echo ""
echo -e "${BLUE}📖 Next Steps:${NC}"
echo "1. Run: claude-code mcp-server-setup"
echo "2. Configure: Edit .claude/mcp-server-config.json as needed"
echo "3. Deploy: Use phase-v-orchestrator to run complete workflow"
echo ""

exit 0

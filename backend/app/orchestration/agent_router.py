"""Agent Router — assigns sub-tasks to the most suitable agent instances."""

# TODO: maintain a skill matrix: {agent_type: {problem_category: accuracy_score}}
# TODO: track current agent load (active tasks per agent)
# TODO: assign tasks using greedy best-fit: highest skill × lowest load
# TODO: support horizontal scaling: spawn extra agent instances under high load

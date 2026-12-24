# Spec Delta

## Purpose

Defines who AI agents are on GitHub and in Git, so that their work can be told from the owner's and stays a proposal
until the owner merges it.

## ADDED Requirements

### Requirement: An account of their own
Agents on the machine SHALL use a GitHub account that belongs to them only. No credential of the owner's GitHub account
SHALL be on the machine in reach of the agent user. [HW] (AC-SKY-AGENT-GITHUB)

#### Scenario: Pull request of an agent
- **WHEN** an agent opens a pull request
- **THEN** GitHub shows the agents' account as the author of the pull request

### Requirement: Merging stays with the owner
The agents' account SHALL have no write access to the owner's repositories. It SHALL propose changes through pull
requests from its own forks. [HW] (AC-SKY-AGENT-GITHUB)

#### Scenario: Merge by an agent
- **WHEN** a process of the agent user tries to merge a pull request in a repository of the owner
- **THEN** GitHub refuses, also when every check has passed

#### Scenario: Push by an agent
- **WHEN** a process of the agent user pushes a branch to a repository of the owner
- **THEN** GitHub refuses

#### Scenario: Workflow changed by an agent
- **WHEN** a pull request of an agent changes a workflow file
- **THEN** its run has no access to the secrets of the owner's repository

### Requirement: Owner as author, agents as committer
Commits of the agent user SHALL name the owner as author and the agents' account as committer. Both SHALL come from the
private inventory. Without them, Git SHALL refuse to commit for the agent user. The repository SHALL NOT contain the
real values. [LOCAL] for the configuration, [HW] for the commits on `main` (AC-SKY-AGENT-GITHUB)

#### Scenario: Identity missing
- **WHEN** the inventory sets no identity and an agent commits
- **THEN** Git stops with an error, and no commit is made

#### Scenario: Commit of an agent
- **WHEN** an agent commits, or rebases its commits
- **THEN** the owner is the author and the agents' account is the committer

#### Scenario: Merged work
- **WHEN** the owner merges a pull request of an agent in the documented way
- **THEN** the owner is the author of the commits on `main`

### Requirement: New work starts from the owner's current state
In a clone made as documented, new branches SHALL start from the owner's repository, and a push without a named remote
SHALL go to the fork. [HW] (AC-SKY-T3-REMOTE)

#### Scenario: Task in T3 Code
- **WHEN** the operator starts a task in a new worktree and asks for a pull request
- **THEN** the branch starts at the owner's current `main`, is pushed to the fork, and the pull request goes to the owner's repository

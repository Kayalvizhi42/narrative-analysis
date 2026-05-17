# Narrative Analysis (Exploratory)

This repository is the starting point for an exploratory narrative-analysis project.

The core idea is to understand how different news agencies cover the same events:
- What they choose to cover
- What they choose to ignore
- How framing and language differ even for similar facts

Over time, this project will expand from mainstream news coverage to social media ecosystems and political amplification networks.

## Project Goal

Build a holistic understanding of how public narratives are formed, repeated, and transformed across:
- News websites
- Social media accounts from the same news channels
- Influential citizen/creator pages (for example, high-follower accounts on Instagram and X)
- Political party communication networks (including IT-wing-style propagation patterns)

## Key Research Questions

1. Coverage selection
- Which topics are covered by which agencies?
- Which major events receive asymmetric coverage?

2. Framing differences
- How semantically similar or different are articles on the same event?
- Which outlets use similar narrative structures or vocabulary?

3. Topic ecosystems
- Can we group articles into common topics and compare how each outlet frames them?
- Are there topic-specific ideological or stylistic clusters?

4. Cross-platform narrative shifts (later phase)
- How does coverage differ between website reporting and social media posts from the same channel?
- How are narratives adapted by influential citizen pages and political actors?

## Planned Analysis Directions

- Semantic analysis
  - Embedding-based similarity between articles/posts
  - Cluster analysis for topic discovery
  - Framing/language drift analysis across outlets and over time

- Network analysis
  - Outlet-topic networks
  - Narrative co-occurrence networks
  - Amplification/repost/mention networks (especially in social media phase)

- Comparative analysis
  - Headline framing comparison
  - Story prominence and frequency differences
  - Timeline comparison of how narratives evolve

## Suggested Project Phases

1. Phase 1: News-site corpus (current focus)
- Collect articles from selected news agencies
- Normalize metadata (date, outlet, topic tags, links)
- Run first-pass semantic clustering and similarity analysis

2. Phase 2: Same-outlet social media extensions
- Collect posts from corresponding outlet accounts (Instagram, X, etc.)
- Compare platform-native framing vs website framing

3. Phase 3: Broader influence ecosystem
- Add high-follower citizen/influencer pages
- Add political communication pages/networks
- Analyze propagation and narrative alignment/divergence

## Current Status

This is an experimental, exploratory project in its early stage.

Initial priorities are:
- Defining data sources
- Building a reproducible data collection + cleaning workflow
- Creating baseline semantic and network analysis pipelines

## Notes

- This repository currently focuses on project framing and research direction.
- Methods and tooling will evolve as data availability and early findings shape the approach.

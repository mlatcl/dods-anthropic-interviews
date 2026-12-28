---
layout: referia
permalink: /08_validate/
# =============================================================================
# Anthropic interviews — 08 hand-validate linked evaluations
# =============================================================================

referia_config_version: 2
title: "Validate linked evaluations"
description: >
  Address review. Read the interview behind each sampled link and code
  whether the link is real. Precision stays empty until the sheet is
  coded and 09_score has run. Quote text stays local.
date: 2026-12-27
seq: 80

inherit:
  directory: .
  filename: 08_sample.md
  along: output
  ignore:
    - cache
    - viewer
    - filters
    - sort
    - display

display:
  layout: side_by_side

# The coder's answers, one row per page. Holds notes on interviews, so it
# stays local.
output:
  type: yaml
  filename: validation_codes.yml
  directory: _data/corpus
  index: link_id
  strict_columns: false
  columns:
    - link_is_real
    - link_notes

viewer:
  - type: Section
    title: What to look for, and how to code
    args:
      open: false
    entries:
      - liquid: |
          **What a link is.** The participant connects a **benefit** of AI
          with a **concern** about AI in their own reasoning. For example, the
          same use helps and harms, a benefit only holds under a condition, or
          a short-term gain undermines something longer-term.

          The interview asks for good and bad experiences separately, so most
          interviews contain both. Both appearing is not a link. Look for the
          participant joining them: "but", "only if", "which means", "the
          problem is that it also".

          **How to code**

          1. Read the link and the evidence quoted for it.
          2. Open the interview below and find the evidence, which is
             highlighted. Read the answers around it, and any others you need
             to understand what the participant meant.
          3. Choose a code, and save.
          4. Move to the next page. Links from one interview come one after
             another.

          You are only judging the links shown. You do not need to look for
          links the model missed.

          | Code | Use it when |
          |---|---|
          | **yes** | The participant states or clearly implies the connection, and the benefit and concern are a fair summary of it |
          | **no** | They mention both without connecting them, the connection is the interviewer's, or the benefit or concern misstates what they said |
          | **unclear** | You cannot decide, even after reading the rest of the interview. Say why in the notes. It counts as not real in the precision |

          Judge whether the link is real, not whether you agree with it. If
          the link is real but its type or wording is slightly off, code
          **yes** and say so in the notes.

          Do not try to identify participants. Cite them by interview ID only.

  - liquid: |
      {{ position }}

  - liquid: |
      ## Is this link real?

      **Benefit:** {{ benefit | escape }}

      **Concern:** {{ concern | escape }}

      **How the model says they are connected:** {{ relationship | escape }}

      ### Evidence quoted from the participant
      {% assign quotes = evidence | split: " || " %}{% for quote in quotes %}
      > {{ quote | escape | newline_to_br | strip_newlines }}
      {% endfor %}
      {% if evidence_status == "partial" %}
      **Only some of this evidence was found in the participant's answers.**
      Check the quotes against the interview.
      {% endif %}

  - type: Section
    title: More about this link
    args:
      open: false
    entries:
      - liquid: |
          | Detail | Model's answer |
          |---|---|
          | Kind of link | {{ link_type | replace: "_", " " }} |
          | Basis | {{ basis | replace: "_", " " }} |
          | How they respond to the tension | {{ response | default: "none given" | escape }} |
          | Kind of response | {{ response_type | replace: "_", " " }} |

  - type: Section
    title: Read the interview
    args:
      open: false
    entries:
      - liquid: "{{ interview_text }}"

review:
  - type: Dropdown
    field: link_is_real
    args:
      description: Does the participant connect this benefit and concern?
      options:
        - ""
        # Quoted: bare yes/no load as YAML booleans, which the scorer cannot read.
        - "yes"
        - "no"
        - unclear

  - type: Textarea
    field: link_notes
    args:
      description: Why, if it was not obvious
      rows: 2

  - type: SaveButton

---

# Validate linked evaluations

Hand-code the links in the sample drawn by `08_sample`. Quote text stays local.

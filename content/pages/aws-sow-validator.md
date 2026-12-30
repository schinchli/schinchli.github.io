---
title: AWS SOW Validator — AI-Assisted Architecture Reviews
description: Shashank Chinchli’s AWS SOW Validator uses an Amazon Bedrock model to read scope documents and deterministic Python rules to check architecture and pricing.
date: 2026-11-29
slug: aws-sow-validator
repo: https://github.com/schinchli/aws-sow-validator
---

A reference implementation by **Shashank Chinchli**, Senior Solutions Architect, exploring how AI can support an AWS scope-of-work review while keeping validation rules inspectable.

## The architecture question

How can an assistant read a scope document without treating every model-generated recommendation as a verified architecture fact?

The project separates interpretation from validation. An Amazon Bedrock model interprets document content (Claude by default in the code, Amazon Nova in the hosted demo); Python and versioned YAML rules check integrations, pricing and recommendations. The useful boundary is explicit: the model extracts and explains, while code applies the checks.

## Decisions in the implementation

- **Make validation reviewable.** Integration catalogs, pricing inputs and rules can be inspected alongside the code.
- **Preserve uncertainty.** An unknown integration is reported as unverified rather than silently accepted.
- **Treat diagrams according to their format.** Mermaid and draw.io source can be parsed; image-based extraction requires human confirmation.
- **Constrain references.** An AWS-source URL allowlist helps keep recommendations tied to accepted source locations.

## What the sample runs establish

The repository documents three sample runs with consistent findings and cost totals, while model-assisted scoring varies. These are author-reported reference runs, rather than a production benchmark or customer outcome. The project is educational and experimental; production use would require additional evaluation, security review and operational controls.

## Explore the work

[Read the implementation and sample results on GitHub](https://github.com/schinchli/aws-sow-validator). The repository is the source for this walkthrough; reviewed 29 November 2026.

For a related implementation boundary, explore [enforcing calendar rules before an AI agent changes state](/calendar-agent/).

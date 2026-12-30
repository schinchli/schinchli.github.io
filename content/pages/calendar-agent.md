---
title: Strands Calendar Agent — Typed Tools and Booking Rules
description: Shashank Chinchli’s TypeScript calendar agent combines Strands Agents, Amazon Bedrock and SQLite with typed tools, conflict checks and confirmed deletion.
date: 2026-11-29
slug: calendar-agent
repo: https://github.com/schinchli/strands-calendar-agent
---

A reference implementation by **Shashank Chinchli**, Senior Solutions Architect, exploring a practical question: how should an AI assistant change application state safely?

## The architecture question

A conversational assistant can understand a booking request, but understanding the request does not establish that the booking is valid. Calendar conflicts and destructive actions need explicit application rules.

The project combines **TypeScript, Strands Agents, Amazon Bedrock, SQLite and Zod**. Typed tools connect the conversation to application functions; database-backed checks run before a calendar write.

## Decisions in the implementation

- **Keep the database authoritative.** Check overlapping bookings before saving a new event.
- **Offer a useful recovery path.** When a booking conflicts, return alternatives for the conversation to discuss.
- **Require explicit deletion confirmation.** The delete tool expects `confirmed: true` before removing an event.
- **Validate tool inputs.** Zod schemas make accepted tool arguments explicit at the application boundary.

These controls enforce specific rules; they do not establish that every interpretation or tool call is correct. Tool authorization, identity, operational monitoring and broader evaluation remain considerations for a production deployment.

## Validation and scope

The README describes nine unit tests for calendar and settings behavior that can run without AWS access. That is a repository-reported test count; this walkthrough does not claim an independently reproduced test run or production reliability result.

## Explore the work

[Read the source and setup instructions](https://github.com/schinchli/strands-calendar-agent), or read my article on [enforcing calendar rules in code](/writing/reliable-ai-tools/). Repository reviewed 29 November 2026.

For another model-and-code boundary, explore the [AWS SOW Validator architecture](/aws-sow-validator/).

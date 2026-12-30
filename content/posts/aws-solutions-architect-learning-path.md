---
title: A free path to AWS Solutions Architect and agentic AI
description: Four tested AWS labs, 15 videos and handwritten notes in one GitHub repository, for the SAA-C03 exam, agentic AI architecture and AWS interviews.
date: 2026-12-30
category: Community learning
image: https://opengraph.githubassets.com/1/schinchli/How-to-Become-an-AWS-Solutions-Architect
imageAlt: GitHub preview of the How to Become an AWS Solutions Architect repository
---

Knowing what an AWS service does is one skill. Explaining why you chose it, what it costs and what happens when it fails is the one architects are asked for.

I built an open learning path around that second skill: watch a topic, deploy it in your own account, check that it works, then delete it.

**[Open the learning path on GitHub](https://github.com/schinchli/How-to-Become-an-AWS-Solutions-Architect)**

## What is inside

The path has three parts, in order.

**1. Architecting on AWS.** Six recorded sessions from the AWS User Group Indore exam series sit beside four hands-on labs: [IAM and least privilege](https://github.com/schinchli/How-to-Become-an-AWS-Solutions-Architect/blob/main/Hands%20on%20Labs/Lab-01-IAM-Fundamentals/README.md), [a static website on S3 and CloudFront](https://github.com/schinchli/How-to-Become-an-AWS-Solutions-Architect/blob/main/Hands%20on%20Labs/Lab-02-S3-CloudFront-Static-Website/README.md), [WordPress on ECS Fargate](https://github.com/schinchli/How-to-Become-an-AWS-Solutions-Architect/blob/main/Hands%20on%20Labs/Lab-03-WordPress-ECS/README.md) and [a serverless app with Lambda and DynamoDB](https://github.com/schinchli/How-to-Become-an-AWS-Solutions-Architect/blob/main/Hands%20on%20Labs/Lab-04-KatalystHQ-Serverless-CRUD/README.md). I deployed, tested and tore down all four in December 2026.

**2. Generative AI with Amazon Bedrock.** Three videos cover foundation models, Knowledge Bases, Guardrails and a content summarizer you build along with the workshop.

**3. Agentic AI.** Six videos published by AWS move from a first agent with Strands Agents, through the Model Context Protocol (MCP), to running agents on Amazon Bedrock AgentCore.

Eight of the videos also carry handwritten notes from my sessions. Select a note to open the recording at that moment.

## If you are preparing for the Solutions Architect Associate exam

SAA-C03 questions describe a requirement and ask for the design that fits it. For each topic:

1. Watch the session and draw the design from memory.
2. Deploy the matching lab and run its checks.
3. Name one alternative, and the requirement that would make you switch to it.

The labs do not cover every exam topic. Use them beside the [official exam guide](https://aws.amazon.com/certification/certified-solutions-architect-associate/) and practice questions.

## If you are moving into agentic AI architecture

An agent is still a workload. It needs an identity, a network path, logs, a budget and a plan for failure, which is why the AWS foundations come first.

Parts 2 and 3 then add the decisions specific to agents:

- **Knowledge:** when should the model answer from your documents instead of its training?
- **Tools:** which actions may the agent take, and which need a person to approve them?
- **Memory:** what should it remember between conversations, and for how long?
- **Operations:** how will you trace what it did, and what each session costs?

Parts 2 and 3 are built by following the videos. The repository does not include its own generative AI lab yet.

## If you are preparing for AWS interviews

A design you have deployed is easier to defend than one you have only read about. After each lab, practise answering aloud:

- **IAM:** a policy allows an action and the request is still denied. Where do you look first?
- **S3 and CloudFront:** why keep the bucket private when the website is public?
- **ECS Fargate:** this lab runs its database inside the task. What is lost when the task stops, and what would you change for production?
- **Serverless:** how does the table design keep one user's notes separate from another's?
- **Generative AI:** when would you choose retrieval over fine-tuning?
- **Agents:** what has to be in place before an agent may change data in production?

Structure each answer the same way: the requirement, the choice, the alternative you rejected, the cost, and the failure you planned for. The labs help here because each one says what it leaves out.

## Before you deploy

The material is free, but AWS usage is billed to your account. Lab 1 costs nothing to run. Labs 2 to 4 create resources that cost money while they exist, so run the cleanup step when you finish. Bedrock and AgentCore usage in parts 2 and 3 is billed too.

## Credits

The exam series is run by [AWS User Group Indore](https://awsugindore.in), which I co-lead with Suyog Mittal, in collaboration with AWS Student Builder Group CHARUSAT. Anekant Jain and Palak Kumrawat joined as guest speakers. The Bedrock sessions were hosted by BeSA Cloud Academy and AI for Bharat, and AWS published the remaining videos.

**[Start with step 1 on GitHub](https://github.com/schinchli/How-to-Become-an-AWS-Solutions-Architect#learning-path-watch-then-build)**. If something in a lab does not work, [open an issue](https://github.com/schinchli/How-to-Become-an-AWS-Solutions-Architect/issues) so the next person does not hit it.

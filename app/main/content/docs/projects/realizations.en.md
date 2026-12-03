---
title: Projects & work
---

## Connecting my skills to real projects

The first version of this page, published in 2025, gave an overview of my projects. It needed more detail to show what I did, which skills I used and what results I achieved. After looking at other portfolios, I decided to document each project individually to better show the range of my experience. You can now use the filters to find projects that interest you.

## Documenting projects while protecting confidentiality

I used Codex and, for work-related data, Copilot to review my projects using material I had collected over time, including progress records, emails and Teams conversations. Before publishing, I needed to anonymise both the projects and their sources to protect confidential information.

I built an agent with three skills and the tools to carry them out.

1. Gather information from sources the agent is authorised to access.
2. Anonymise the information collected.
3. Write each project profile using a consistent structure and save it in Markdown using a template.

This first pass produced around 100 short project profiles. I reviewed them one at a time and expanded them with help from ChatGPT. The first pass is loosely analogous to *pooling* in a convolutional neural network (CNN). It reduces the amount of information while retaining the main features. Reviewing the profiles adds context and detail back in.

## Asking the portfolio questions with an AI agent

I also wanted to show how I build an AI agent in practice. I set up a retrieval-augmented generation (RAG) system. When someone asks a question, the system finds relevant passages in the project profiles and passes them to the model to use as the basis for its answer.

I tested a 4-bit quantised version of LFM3 that takes up about 1 GB. It worked for this use case on my computer, but tests in the hosted environment showed slow response times, inconsistent answers and frequent crashes. I chose the OpenAI API for the online version.

To limit abuse, I capped the number of requests and added controls to block IP addresses or disable the online service.

## Tailoring my application to a role or job opening

I’m developing three more features to assess how well my experience fits a type of role, evaluate my fit for a specific job opening and draft a tailored CV that highlights the projects most relevant to that opening. I’ll run these features locally so I can control how my project profiles are used.

Platforms such as Apec and LinkedIn already offer similar tools. Their assessments can be broad when the online CV gives only a brief overview of someone’s experience. By working from detailed project profiles, I aim to explain more clearly how my experience meets the requirements of a role.

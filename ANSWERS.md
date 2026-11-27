# CENG413 HW-3 - Written Answers

## 1. What is the difference between a readiness and a liveness probe?

A readiness probe checks whether a container is ready to receive traffic. If it fails, Kubernetes stops routing normal Service traffic to that Pod without restarting the container.

A liveness probe checks whether a container is still alive and functioning. If it repeatedly fails, Kubernetes restarts the container.

In this project, the /ready endpoint checks Redis connectivity, while the /health endpoint checks whether the Flask application is running.

During the readiness failure experiment, one application Pod became Not Ready (0/1), while its restart count remained 0. After restoring readiness, the Pod returned to Ready (1/1).

## 2. Why is a Secret not the same as encryption?

A Kubernetes Secret is an object used to store sensitive information, such as passwords and tokens, separately from application code and container images.

Secret data is commonly represented using Base64 encoding, which is not encryption because it can be easily decoded.

Additional security measures, such as encryption at rest and Role-Based Access Control (RBAC), are necessary to protect sensitive information.

In this project, the Redis password is provided through a Kubernetes Secret instead of being hardcoded in the application or container image. Only a demonstration password is used.

## 3. What happens when a container crosses its memory limit?

When a container exceeds its configured memory limit, the operating system may terminate its process through the Out-of-Memory (OOM) mechanism.

Kubernetes typically reports this termination as OOMKilled. The container may then be restarted according to its restart policy.

Unlike memory limits, exceeding a CPU limit generally results in CPU throttling rather than container termination.

In this project, CPU and memory requests and limits are configured to support resource management and prevent uncontrolled resource consumption.

## AI Assistant Usage

I used an AI assistant to help prepare Kubernetes manifests, understand Kubernetes commands, troubleshoot the setup, and organize my written explanations. I ran the commands myself and verified the application behavior using Docker Desktop, VS Code, and Killercoda.
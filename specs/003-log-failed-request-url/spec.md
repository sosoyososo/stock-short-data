# Feature Specification: Log Failed Request URLs for Debugging

**Feature Branch**: `003-log-failed-request-url`
**Created**: 2026-02-05
**Status**: Draft
**Input**: User description: "Log failed request URLs for debugging network issues"

## Problem Description

When network requests fail, users cannot easily identify which specific API endpoint caused the problem. Without knowing the exact URL that failed, debugging network issues becomes difficult and time-consuming.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Network Debugging (Priority: P1)

As a user, I want to see the exact URL that failed when a network request errors, so that I can identify which API endpoint is problematic and take appropriate action.

**Why this priority**: This is critical for debugging - users need to know which endpoint failed to diagnose whether the issue is with their network, the proxy, or the API server.

**Independent Test**: Can be tested by intentionally causing network failures and verifying that the failed URL is visible in error messages.

**Acceptance Scenarios**:

1. **Given** a network request fails due to a connection error, **When** the error is logged, **Then** the error message MUST include the full URL that was requested.

2. **Given** a network request fails due to a timeout, **When** the error is logged, **Then** the error message MUST include the full URL and timeout details.

3. **Given** a network request fails due to an HTTP error (4xx or 5xx), **When** the error is logged, **Then** the error message MUST include the full URL and the HTTP status code.

---

### User Story 2 - Request URL Visibility (Priority: P1)

As a user, I want failed request URLs to be visible in both console output and log files, so that I can diagnose issues regardless of how I access the logs.

**Why this priority**: Users may run the tool in different environments and need consistent access to debugging information.

**Acceptance Scenarios**:

1. **Given** a network request fails during console execution, **When** the error is printed, **Then** the failed URL MUST be visible in the console output.

2. **Given** a network request fails and logging is configured to write to a file, **When** the error is logged, **Then** the log file MUST contain the failed URL.

---

### Edge Cases

- What happens when the URL contains sensitive query parameters (e.g., API keys)?
- How are URLs with very long query strings handled?
- What if the URL construction itself fails before the request is made?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When a network request fails with a connection error, the system MUST log the full URL including all query parameters.
- **FR-002**: When a network request fails with a timeout, the system MUST log the full URL and timeout duration.
- **FR-003**: When a network request fails with an HTTP error (4xx or 5xx), the system MUST log the full URL and the HTTP status code.
- **FR-004**: All failed request URLs MUST be visible in both console output and log files.
- **FR-005**: The error message MUST include a clear indicator that the URL is the requested endpoint.

### Key Entities

- **FailedRequestInfo**: Container for failed request information including URL, error type, timestamp, and error details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of failed network requests include the full URL in error messages (verifiable through testing).
- **SC-002**: Users can identify which specific API endpoint failed without needing to look at source code.
- **SC-003**: Debugging time for network issues is reduced because the failed URL is immediately visible.
- **SC-004**: Error messages are consistent in format across different failure types.

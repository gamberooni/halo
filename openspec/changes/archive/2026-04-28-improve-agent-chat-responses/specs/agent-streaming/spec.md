## ADDED Requirements

### Requirement: WebSocket chat handler streams agent response tokens incrementally
The system SHALL use `agent.run_stream()` instead of `agent.run()` in the WebSocket chat handler. As the model generates tokens, the handler SHALL send each incremental text chunk to the WebSocket client as a JSON frame `{"type": "delta", "content": "<chunk>"}`. When the stream is complete, the handler SHALL send a final frame `{"type": "done"}`. The complete assembled response SHALL be persisted to the DB as the assistant message.

#### Scenario: Customer receives incremental tokens
- **WHEN** a customer sends a message and the agent begins generating a response
- **THEN** the WebSocket client receives multiple `{"type": "delta", "content": "..."}` frames before the final `{"type": "done"}` frame

#### Scenario: Complete response is persisted
- **WHEN** the streaming response finishes
- **THEN** the full assembled text is stored as a single assistant message in the `messages` table

#### Scenario: Empty stream produces done frame
- **WHEN** the agent produces an empty response
- **THEN** the client still receives a `{"type": "done"}` frame with no preceding delta frames

### Requirement: WebSocket client can detect end of agent response
The system SHALL guarantee that every agent invocation produces exactly one `{"type": "done"}` frame, regardless of whether the response was streamed incrementally or produced as a single chunk. This allows clients to reliably detect when the assistant has finished responding.

#### Scenario: Done frame always sent
- **WHEN** an agent response completes, whether via streaming or a single-chunk response
- **THEN** exactly one `{"type": "done"}` frame is sent to the client for that turn

#### Scenario: Error during streaming sends error frame then done
- **WHEN** an exception occurs mid-stream
- **THEN** the client receives an error message followed by `{"type": "done"}` so the client is not left waiting

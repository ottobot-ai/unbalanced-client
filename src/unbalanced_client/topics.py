from enum import StrEnum


class Topic(StrEnum):
    COMMAND_SCATTER_PLAN_START = "scatter:plan:start"
    EVENT_SCATTER_PLAN_STARTED = "scatter:plan:started"
    EVENT_SCATTER_PLAN_PROGRESS = "scatter:plan:progress"
    EVENT_SCATTER_PLAN_ENDED = "scatter:plan:ended"
    COMMAND_SCATTER_MOVE = "scatter:move"
    COMMAND_SCATTER_COPY = "scatter:copy"
    COMMAND_SCATTER_VALIDATE = "scatter:validate"
    COMMAND_GATHER_PLAN_START = "gather:plan:start"
    EVENT_GATHER_PLAN_STARTED = "gather:plan:started"
    EVENT_GATHER_PLAN_PROGRESS = "gather:plan:progress"
    EVENT_GATHER_PLAN_ENDED = "gather:plan:ended"
    COMMAND_GATHER_MOVE = "gather:move"
    EVENT_TRANSFER_STARTED = "transfer:started"
    EVENT_TRANSFER_PROGRESS = "transfer:progress"
    EVENT_TRANSFER_ENDED = "transfer:ended"
    EVENT_OPERATION_ERROR = "operation:error"
    COMMAND_REMOVE_SOURCE = "remove:source"
    COMMAND_REPLAY = "replay"
    COMMAND_STOP = "stop"

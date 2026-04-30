from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    model_config = ConfigDict(extra="allow")


class AuthStatus(BaseSchema):
    enabled: bool
    configured: bool
    authenticated: bool
    username: str
    csrfToken: str


class Config(BaseSchema):
    version: str
    dryRun: bool
    notifyPlan: int
    notifyTransfer: int
    reservedAmount: int
    reservedUnit: str
    rsyncArgs: list[str]
    verbosity: int
    refreshRate: int
    authEnabled: bool
    authUsername: str


class Disk(BaseSchema):
    id: int
    name: str
    path: str
    device: str
    type: str
    fsType: str
    free: int
    size: int
    serial: str
    status: str


class Unraid(BaseSchema):
    numDisks: int
    numProtected: int
    synced: datetime
    syncErrs: int
    resync: int
    resyncPos: int
    state: str
    size: int
    free: int
    disks: list[Disk]


class Command(BaseSchema):
    id: str
    src: str
    dst: str
    entry: str
    size: int
    transferred: int
    status: int


class Operation(BaseSchema):
    id: str
    opKind: int
    started: datetime
    finished: datetime
    bytesToTransfer: int
    bytesTransferred: int
    dryRun: bool
    rsyncArgs: list[str]
    rsyncStrArgs: str
    commands: list[Command]
    completed: float
    speed: float
    remaining: str
    deltaTransfer: int
    line: str


class History(BaseSchema):
    version: int
    lastChecked: datetime | None = None
    items: dict[str, Operation]
    order: list[str]


class Item(BaseSchema):
    name: str
    size: int
    path: str
    location: str
    blocksUsed: int


class Bin(BaseSchema):
    size: int
    items: list[Item]
    blocksUsed: int


class VDisk(BaseSchema):
    path: str
    currentFree: int
    plannedFree: int
    bin: Bin | None = None
    src: bool
    dst: bool


class Plan(BaseSchema):
    started: datetime
    ended: datetime
    chosenFolders: list[str]
    ownerIssue: int
    groupIssue: int
    folderIssue: int
    fileIssue: int
    vdisks: dict[str, VDisk]
    target: str = ""
    bytesToTransfer: int


class Node(BaseSchema):
    id: str
    label: str
    parent: str
    leaf: bool
    dir: bool


class Branch(BaseSchema):
    nodes: dict[str, Node]
    order: list[str]


class State(BaseSchema):
    status: int
    unraid: Unraid | None = None
    operation: Operation | None = None
    history: History | None = None


class Packet(BaseSchema):
    topic: str
    payload: Any

from __future__ import annotations

from halo.infrastructure.orm.base import Base as Base

from halo.infrastructure.orm.appointments import Appointment as Appointment
from halo.infrastructure.orm.auth import TokenBlacklist as TokenBlacklist
from halo.infrastructure.orm.auth import User as User
from halo.infrastructure.orm.availability import (
    AvailabilityOverride as AvailabilityOverride,
)
from halo.infrastructure.orm.availability import (
    AvailabilityRule as AvailabilityRule,
)
from halo.infrastructure.orm.availability import (
    AvailabilityRuleService as AvailabilityRuleService,
)
from halo.infrastructure.orm.availability import (
    EmployeeSchedule as EmployeeSchedule,
)
from halo.infrastructure.orm.availability import (
    EmployeeScheduleService as EmployeeScheduleService,
)
from halo.infrastructure.orm.blasts import Blast as Blast
from halo.infrastructure.orm.blasts import BlastOptOut as BlastOptOut
from halo.infrastructure.orm.blasts import BlastRecipient as BlastRecipient
from halo.infrastructure.orm.chat import Conversation as Conversation
from halo.infrastructure.orm.chat import Message as Message
from halo.infrastructure.orm.closures import BusinessClosure as BusinessClosure
from halo.infrastructure.orm.customer_relations import (
    CustomerAIInsights as CustomerAIInsights,
)
from halo.infrastructure.orm.customer_relations import (
    CustomerLink as CustomerLink,
)
from halo.infrastructure.orm.customer_relations import (
    CustomerNote as CustomerNote,
)
from halo.infrastructure.orm.customer_relations import (
    MergeSuggestion as MergeSuggestion,
)
from halo.infrastructure.orm.customers import Customer as Customer
from halo.infrastructure.orm.employees import Employee as Employee
from halo.infrastructure.orm.employees import EmployeeService as EmployeeService
from halo.infrastructure.orm.leaves import EmployeeLeave as EmployeeLeave
from halo.infrastructure.orm.outlets import EmployeeOutlet as EmployeeOutlet
from halo.infrastructure.orm.outlets import Outlet as Outlet
from halo.infrastructure.orm.outlets import OutletService as OutletService
from halo.infrastructure.orm.services import Service as Service
from halo.infrastructure.orm.templates import (
    MetaTemplateConfig as MetaTemplateConfig,
)
from halo.infrastructure.orm.templates import ReplySnippet as ReplySnippet

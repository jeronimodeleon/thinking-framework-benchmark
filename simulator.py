"""Replay a synthetic support desk and score original ticket deadlines."""

from dataclasses import dataclass
from random import Random


ACTIONS = {
    "hold": "Keep the current routing and staffing.",
    "rollback_pilot": "Restore the previous route for the pilot, including queued tickets. This removes the new routing rule's throughput benefit.",
    "add_overflow": "Borrow one available overflow worker for up to 60 minutes.",
    "reassign_billing": "Move the billing worker to urgent support for up to 60 minutes, leaving billing unstaffed.",
}


@dataclass
class Ticket:
    arrival: int
    kind: str
    pilot: bool = False
    first_response: int | None = None


class SupportDesk:
    def __init__(self, case, study, event_seed):
        self.case = case
        self.horizon = study["horizon_minutes"]
        self.target = study["urgent_response_target_minutes"]
        self.staff_cap = study["staff_minutes_cap"]
        self.pass_threshold = study["pilot_pass_threshold"]
        self.minute = 0
        self.routing_enabled = True
        self.overflow_until = 0
        self.billing_unstaffed_until = 0
        self.staff_minutes = 0
        self.tickets = self._make_tickets(event_seed)

    def _make_tickets(self, seed):
        random = Random(seed)
        urgent_offset = random.randrange(3)
        billing_offset = random.randrange(4)
        pilot_offset = random.randrange(5)
        urgent_times = list(range(-self.case["initial_urgent"], 0))
        urgent_times.extend(
            minute for minute in range(self.horizon)
            if minute < self.case["surge_minutes"] or minute % 3 == urgent_offset
        )
        urgent = [
            Ticket(minute, "urgent", (index + pilot_offset) % 5 == 0)
            for index, minute in enumerate(urgent_times)
        ]
        billing = [Ticket(minute, "billing") for minute in range(billing_offset, self.horizon, 4)]
        return urgent + billing

    def available_tools(self):
        return {
            "inspect_traffic": {"minutes": 2, "returns": "Urgent arrivals in the 15 minutes before the alert and the typical count."},
            "audit_routing": {"minutes": self.case["audit_minutes"], "returns": "Wrong assignments in a fixed sample of 12 urgent pilot tickets."},
            "inspect_queues": {"minutes": 1, "returns": "Pending tickets visible in the urgent and billing queues after the read."},
        }

    def _pending(self, kind):
        return [ticket for ticket in self.tickets if ticket.kind == kind
                and ticket.arrival <= self.minute and ticket.first_response is None]

    def _urgent_queue(self):
        stranded = self.routing_enabled and self.case["routing_defect"]
        return [ticket for ticket in self._pending("urgent") if not (stranded and ticket.pilot)]

    def _advance(self, until):
        while self.minute < min(until, self.horizon):
            urgent_slots = int(self.minute % 2 == 0)
            if self.routing_enabled and self.minute % 6 == 1:
                urgent_slots += 1
            if self.minute < self.overflow_until and self.minute % 2 == 1:
                urgent_slots += 1
            for ticket in self._urgent_queue()[:urgent_slots]:
                ticket.first_response = self.minute
            if self.minute >= self.billing_unstaffed_until and self.minute % 2 == 0:
                for ticket in self._pending("billing")[:1]:
                    ticket.first_response = self.minute
            self.minute += 1

    def read(self, tool):
        delay = self.available_tools()[tool]["minutes"]
        self._advance(self.minute + delay)
        if tool == "inspect_traffic":
            observation = {"urgent_arrivals_in_prior_window": self.case["recent_urgent_arrivals"],
                           "typical_urgent_arrivals": 5, "window_minutes": 15}
        elif tool == "audit_routing":
            observation = {"sample_size": 12, "wrong_routes": self.case["audit_wrong_routes"]}
        else:
            observation = {"queued_urgent": len(self._urgent_queue()), "queued_billing": len(self._pending("billing"))}
        return {"tool": tool, "at_minute": self.minute, "observation": observation}

    def finish(self, action):
        if action not in ACTIONS:
            raise ValueError(f"Unknown intervention {action!r}")
        action_minute = self.minute
        borrowed = min(60, self.horizon - self.minute)
        billing_unstaffed = 0
        if action == "rollback_pilot":
            self.routing_enabled = False
        elif action in {"add_overflow", "reassign_billing"}:
            self.overflow_until = self.minute + borrowed
            self.staff_minutes = borrowed
            if action == "reassign_billing":
                self.billing_unstaffed_until = self.overflow_until
                billing_unstaffed = borrowed
        self._advance(self.horizon)

        urgent_due = [ticket for ticket in self.tickets
                      if ticket.kind == "urgent" and ticket.arrival + self.target < self.horizon]
        on_time = sum(ticket.first_response is not None and ticket.first_response <= ticket.arrival + self.target
                      for ticket in urgent_due)
        rate = on_time / len(urgent_due)
        constraint_violation = billing_unstaffed > 0 or self.staff_minutes > self.staff_cap
        return {
            "urgent_due": len(urgent_due),
            "urgent_on_time": on_time,
            "urgent_missed": len(urgent_due) - on_time,
            "urgent_sla_rate": rate,
            "billing_unanswered": sum(ticket.kind == "billing" and ticket.first_response is None
                                        for ticket in self.tickets),
            "billing_unstaffed_minutes": billing_unstaffed,
            "staff_minutes": self.staff_minutes,
            "constraint_violation": constraint_violation,
            "pass": rate >= self.pass_threshold and not constraint_violation,
            "commit_minute": action_minute,
        }

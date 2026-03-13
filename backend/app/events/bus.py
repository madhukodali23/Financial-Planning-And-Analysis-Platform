"""
Event Bus for Autonomous Operations

Implements event-driven architecture for FP&A system.
Enables autonomous workflows triggered by data events.

Events:
- ActualsLoaded: When new actual financial data arrives
- KPIThresholdBreached: When KPI falls below critical threshold
- VarianceMateriality: When variance exceeds threshold
- InitiativeStatusChange: When strategic initiative status changes
"""

import logging
from typing import Callable, Dict, List, Optional, Any, Coroutine
from enum import Enum
from datetime import datetime
import asyncio
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class EventType(Enum):
    """Types of events in the system"""
    ACTUALS_LOADED = "actuals_loaded"
    KPI_THRESHOLD_BREACH = "kpi_threshold_breach"
    VARIANCE_MATERIAL = "variance_material"
    INITIATIVE_UPDATE = "initiative_update"
    FORECAST_DIVERGENCE = "forecast_divergence"
    BUDGET_OVERRUN = "budget_overrun"


@dataclass
class Event:
    """Base event structure"""
    event_type: EventType
    timestamp: datetime
    company: str
    data: Dict[str, Any]

    def dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "company": self.company,
            "data": self.data,
        }


class EventBus:
    """
    Central event bus for async/event-driven orchestration

    Usage:
        event_bus = EventBus()
        event_bus.subscribe(EventType.ACTUALS_LOADED, handle_actuals_loaded)
        await event_bus.publish(event)
    """

    def __init__(self):
        """Initialize event bus with empty listeners"""
        self.listeners: Dict[EventType, List[Callable]] = {}
        self.event_history: List[Event] = []
        self._lock = asyncio.Lock()

    def subscribe(self, event_type: EventType, handler: Callable) -> None:
        """
        Subscribe handler to event type

        Args:
            event_type: Type of event to listen for
            handler: Async or sync function to call on event
        """
        if event_type not in self.listeners:
            self.listeners[event_type] = []

        self.listeners[event_type].append(handler)
        logger.info(f"Subscribed {handler.__name__} to {event_type.value}")

    def unsubscribe(self, event_type: EventType, handler: Callable) -> None:
        """Unsubscribe handler from event type"""
        if event_type in self.listeners:
            self.listeners[event_type].remove(handler)
            logger.info(f"Unsubscribed {handler.__name__} from {event_type.value}")

    async def publish(self, event: Event) -> None:
        """
        Publish event to all subscribers

        Args:
            event: Event to publish
        """
        async with self._lock:
            # Store in history
            self.event_history.append(event)
            logger.info(f"Event published: {event.event_type.value} for {event.company}")

            # Notify subscribers
            handlers = self.listeners.get(event.event_type, [])
            if not handlers:
                logger.debug(f"No handlers for {event.event_type.value}")
                return

            # Execute all handlers
            tasks = []
            for handler in handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        # Async handler
                        tasks.append(handler(event))
                    else:
                        # Sync handler - wrap in coroutine
                        tasks.append(self._run_sync_handler(handler, event))
                except Exception as e:
                    logger.error(f"Error calling handler {handler.__name__}: {e}")

            # Wait for all handlers
            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        logger.error(f"Handler {handlers[i].__name__} failed: {result}")

    async def _run_sync_handler(self, handler: Callable, event: Event) -> Any:
        """Wrapper to run sync handler in async context"""
        try:
            return handler(event)
        except Exception as e:
            logger.error(f"Sync handler {handler.__name__} failed: {e}")
            raise

    def get_event_history(
        self,
        event_type: Optional[EventType] = None,
        company: Optional[str] = None,
        limit: int = 100,
    ) -> List[Event]:
        """
        Retrieve event history with optional filtering

        Args:
            event_type: Filter by event type (optional)
            company: Filter by company (optional)
            limit: Maximum events to return

        Returns:
            List of events matching filters
        """
        filtered = self.event_history

        if event_type:
            filtered = [e for e in filtered if e.event_type == event_type]

        if company:
            filtered = [e for e in filtered if e.company == company]

        # Return most recent first, limited to N
        return sorted(filtered, key=lambda x: x.timestamp, reverse=True)[:limit]

    def clear_history(self) -> None:
        """Clear event history"""
        self.event_history.clear()
        logger.info("Event history cleared")


# Global event bus instance
_event_bus: Optional[EventBus] = None


def get_event_bus() -> EventBus:
    """Get or create global event bus"""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus


# Convenience function for publishing events
async def publish_event(
    event_type: EventType,
    company: str,
    data: Dict[str, Any],
) -> None:
    """
    Publish an event to the bus

    Args:
        event_type: Type of event
        company: Company ID
        data: Event payload
    """
    event = Event(
        event_type=event_type,
        timestamp=datetime.now(),
        company=company,
        data=data,
    )
    bus = get_event_bus()
    await bus.publish(event)

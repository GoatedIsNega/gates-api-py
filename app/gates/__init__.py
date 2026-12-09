from app.gates.base import REGISTRY


def gate(name, label=None, category="charge", price=None, timeout=120.0, mass=True):
    def register(adapter):
        REGISTRY.add(
            name=name,
            label=label or name,
            adapter=adapter,
            category=category,
            price=price,
            timeout=timeout,
            mass=mass,
        )
        return adapter

    return register


def autoload():
    from app.gates import registry

    registry.discover()


__all__ = ["REGISTRY", "gate", "autoload"]

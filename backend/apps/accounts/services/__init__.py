"""Credit domain service.

Encapsulates the business rules around the credit balance (costs, top-up
cooldown) and exposes the domain exceptions the API layer maps to HTTP codes.
It delegates every database access to :mod:`apps.accounts.repositories`.
"""

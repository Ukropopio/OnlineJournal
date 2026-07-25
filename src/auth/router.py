import logging
from typing import List
from uuid import UUID

from fastapi import Depends, APIRouter, HTTPException

from src.dependencies import get_account_storage
from src.models.account import Account, AccountOptional
from src.services.account_storage import AccountStorage

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/accounts", response_model=List[Account],
            description="Gets list of accounts",
            tags=["Crud operations with accounts"])
def get_accounts(service: AccountStorage = Depends(get_account_storage)):
    accounts = service.get_accounts()
    if not accounts:
        logger.error(f"No accounts found for service {service}")
        raise HTTPException(status_code=404, detail="There are no accounts")
    return accounts

@router.get("/accounts/{account_id}",
            response_model=Account,
            description="Gets account by id",
            tags=["Crud operations with accounts"])
def get_account(account_id: UUID, service: AccountStorage = Depends(get_account_storage)):
    account = service.get_account(account_id)
    if not account:
        logger.error(f"User with id {account_id} not found")
        raise HTTPException(status_code=404, detail="Account not found")
    return account

@router.put("/accounts/{account_id}",
            response_model=Account,
            description="Changes any field in account",
            tags=["Crud operations with accounts"])
def update_account(acc: Account,
                   account_id: UUID,
                   service: AccountStorage = Depends(get_account_storage)):

    account = service.get_account(account_id)
    if not account:
        logger.error(f"User with id {account_id} not found")
        raise HTTPException(status_code=404, detail="Account not found")
    return service.update_account(account_id, acc)

@router.delete("/accounts/{account_id}",
            response_model=bool,
            description="Deletes account from database",
            tags=["Crud operations with accounts"])
def delete_account(account_id: UUID, service: AccountStorage = Depends(get_account_storage)):
    account = service.get_account(account_id)
    if not account:
        logger.error(f"User with id {account_id} not found")
        raise HTTPException(status_code=404, detail="Account not found")
    return service.delete_account(account_id)

@router.patch("/accounts/{account_id}/role",
            response_model=Account,
            description="Changes role on account",
            tags=["Crud operations with accounts"])
def update_role(acc: AccountOptional,
                account_id: UUID,
                service: AccountStorage = Depends(get_account_storage)):

    account = service.get_account(account_id)
    if not account:
        logger.error(f"User with id {account_id} not found")
        raise HTTPException(status_code=404, detail="Account not found")
    return service.update_account(account_id, acc)
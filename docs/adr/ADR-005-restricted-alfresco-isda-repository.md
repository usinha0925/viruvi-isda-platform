# ADR-005: Restricted Alfresco ISDA Repository Access

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

Storing synthetic ISDA agreements in a shared folder does not represent an enterprise
repository. Contract libraries are typically organized in business sites and protected
by folder-level permissions. The application must access the ISDA repository through
an identity with explicit access to that folder, rather than relying on Alfresco's
global administrator.

## Decision

Store generated agreements in the configured Alfresco folder node
`workspace://SpacesStore/d6aecc2f-756d-4f67-aecc-2f756d9f6754`, whose primary path is
`/app:company_home/st:sites/cm:isda-contracts/cm:documentLibrary/cm:Executed_x0020_Contracts`.
Configure its node ID with `ALFRESCO_FOLDER_NODE_ID` and verify that the configured
node is a folder before uploading. Configure the application to authenticate as
`isda_admin`; Alfresco permissions for that identity must grant the required access
to the repository folder. Do not use the global administrator account.

## Consequences

- **Positive:** The synthetic repository models a real-world ISDA contract library
  and validates that application operations work with folder-scoped permissions.
- **Trade-off:** The Alfresco administrator must provision and maintain the folder
  permissions for `isda_admin`; application startup fails if the node ID is missing,
  inaccessible, or does not identify a folder.

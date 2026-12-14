# Star Schema Diagram

```mermaid
erDiagram
    FACT_SALES {
        int row_id PK
        string order_id
        date order_date
        string product_id FK
        int region_id FK
        decimal sales
    }
    DIM_PRODUCT {
        string product_id PK
        string product_name
        string category
        string sub_category
    }
    DIM_REGION {
        int region_id PK
        string region_name
    }
    FACT_SALES }o--|| DIM_PRODUCT : "belongs to"
    FACT_SALES }o--|| DIM_REGION : "sold in"
```

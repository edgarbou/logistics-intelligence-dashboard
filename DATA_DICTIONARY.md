
### 1. Column Meanings (33 Columns)

#### Identifiers & Volume
| Column | Meaning |
| :--- | :--- |
| `fulfillment_shipment_id` | Unique ID for the fulfillment shipment record. |
| `order_id` | Customer order ID (multiple rows can share an `order_id` if split or tied to multiple CS contacts). |
| `shipments` | Shipment count per row (`1`). |
| `packages` | Number of physical packages/boxes inside the shipment. |
| `volume_type` | Package size/handling tier (`S`, `M`, `B`, `SB`, `SS` — e.g., standard, medium, bulky/heavy-bulky classes). |

#### Routing & Carrier
| Column | Meaning |
| :--- | :--- |
| `carrier` | Delivery carrier / 3PL provider (`SEMRE`, `ATTOL`, `ANNAES`, `IAK`, `KOLA`, `PALCE`). |
| `warehouse_type` | Fulfillment channel/node category (`IN` = In-network FC, `DF` = Direct Fulfillment/Drop-ship, `SF` = Seller/Special Fulfillment, `VF` = Vendor Flex). |
| `network_type` | Whether the delivery ran `In network` (internal carrier network) or `Out of network` (external 3PL). |
| `origin_node` | Originating warehouse / fulfillment center code (e.g., `XDTM3-A`, `XXFRJ-A`). |
| `dest_postal_code` | Destination delivery postal/ZIP code. |
| `country` | Destination country code (`DE`, `UK`, `FR`, `ES`, `IT`, `AT`, `PT`, `LU`). |
| `sd_flag` | Scheduled Delivery flag (`Scheduled` vs. `Unscheduled` delivery appointment). |

#### Dates, Promises & Lead Times
| Column | Meaning |
| :--- | :--- |
| `order_day` | Date the customer placed the order. |
| `slam_date` | **SLAM** (*Scan, Label, Apply, Manifest*) date — when the package was packed, labeled, and manifested at the node. |
| `ship_day` | Date the shipment physically left the origin node / handed over to the carrier. |
| `actual_delivery_day` | Actual date the package was delivered to the customer. |
| `clockstop` | Date the delivery SLA clock stopped (delivery, first attempt, or pickup-point drop-off). |
| `external_ead` | **External EAD** (*Estimated Arrival Date*) shown externally. |
| `internal_ead` | **Internal EAD** (*Estimated Arrival Date*) estimated internally. |
| `external_pdd` | **External PDD** (*Promised Delivery Date*) promised to the customer. |
| `internal_pdd` | **Internal PDD** (*Promised Delivery Date*) targeted internally. |
| `last_pdd_made` | Most recent PDD after any reschedules or promise updates. |
| `dea_week (pdd week)` | Reporting period bucket tied to the Promised Delivery Date (e.g., `Jan-24`, `Feb-24`). |
| `c2d` | **Click-to-Deliver** duration (days from order click to actual delivery). |
| `c2p` | **Click-to-Promise** duration (days from order click to promised delivery). |

#### SLA, Scans & Reschedules
| Column | Meaning |
| :--- | :--- |
| `dea_success` | **Delivery Estimate Accuracy** outcome (`Y` = On-time, `N` = Missed/Late, blank = not evaluated/pending). |
| `dea_miss_type` | Root-cause bucket (`Planning Systems`, `3P`, `External Fulfillment`, `Vendor`, `FC`, `Misc`). *Note: `Misc` is often populated even when `dea_success = Y`, so filter `dea_success = "N"` when analyzing misses.* |
| `number_of_reschedules` | Number of times the delivery date/appointment was rescheduled. |
| `scan_X41` | Whether carrier checkpoint scan **X41** was recorded (`Y` / `N`). |
| `scan_X42` | Whether carrier checkpoint scan **X42** was recorded (`Y` / `N`). |

#### Customer Experience & Defects
| Column | Meaning |
| :--- | :--- |
| `number_of_contacts` | Number of Customer Service (CS) contacts for the shipment. |
| `contact_cs_bucket` | Reason category for the CS contact (`Late Shipment`, `WMS`, `Damages`, `Services`, `Undelivered`, `Stuck Order`, `Other - Delivery Related`). |
| `concession_bucket_l1` | Level-1 customer concession/defect category (`Late Delivery`, `Damaged`, `Not Delivered, Undeliverable`, `Return Error`, `Delivered Not Received`). Blank/`""` means no concession. |

---

### 2. Measure Meanings (11 Measures)

| Measure | Meaning | Used On |
| :--- | :--- | :--- |
| `Total Shipments` | Total number of shipment rows in the current filter context. | All Pages |
| `Total Packages` | Sum of physical packages across all shipments. | Page 1 |
| `DEA Success Rate` | % of evaluated shipments delivered on time (`dea_success = "Y"` out of all non-blank `dea_success` rows). | Pages 1 & 2 |
| `Total Concessions` | Count of shipments with a non-blank, non-empty `concession_bucket_l1` (uses `KEEPFILTERS` so chart slices keep their individual category totals). | Page 3 |
| `Concession Rate` | % of total shipments that resulted in a customer concession. | Pages 1 & 3 |
| `Total Contacts` | Sum of all customer service contacts (`number_of_contacts`). | Pages 1 & 3 |
| `Contact Rate (per 1K)` | Average customer service contacts per 1,000 shipments. | Page 3 |
| `Total Reschedules` | Sum of delivery reschedules (`number_of_reschedules`). | Page 2 |
| `Avg Reschedules per Shipment` | Average number of reschedules per shipment. | Model helper |
| `Scan X41 Rate` | % of shipments that received an `X41` milestone scan (`"Y"`). | Page 2 |
| `Scan X42 Rate` | % of shipments that received an `X42` milestone scan (`"Y"`). | Page 2 |

---

### 3. Complete Measure Code (Valid TMDL Syntax)

This is the full, clean block stored inside `Project.SemanticModel\definition\tables\raw_data_logistics_dashboard_clean.tmdl`:

```tmdl
	measure 'Total Shipments' = COUNTROWS('raw_data_logistics_dashboard_clean')
		formatString: #,0

	measure 'Total Packages' = SUM('raw_data_logistics_dashboard_clean'[packages])
		formatString: #,0

	measure 'DEA Success Rate' = DIVIDE(CALCULATE(COUNTROWS('raw_data_logistics_dashboard_clean'), 'raw_data_logistics_dashboard_clean'[dea_success] = "Y"), CALCULATE(COUNTROWS('raw_data_logistics_dashboard_clean'), NOT(ISBLANK('raw_data_logistics_dashboard_clean'[dea_success]))), 0)
		formatString: 0.0%

	measure 'Concession Rate' = DIVIDE(CALCULATE(COUNTROWS('raw_data_logistics_dashboard_clean'), NOT(ISBLANK('raw_data_logistics_dashboard_clean'[concession_bucket_l1])) && 'raw_data_logistics_dashboard_clean'[concession_bucket_l1] <> ""), [Total Shipments], 0)
		formatString: 0.0%

	measure 'Total Contacts' = SUM('raw_data_logistics_dashboard_clean'[number_of_contacts])
		formatString: #,0

	measure 'Total Reschedules' = SUM('raw_data_logistics_dashboard_clean'[number_of_reschedules])
		formatString: #,0

	measure 'Avg Reschedules per Shipment' = DIVIDE([Total Reschedules], [Total Shipments], 0)
		formatString: 0.00

	measure 'Scan X41 Rate' = DIVIDE(CALCULATE(COUNTROWS('raw_data_logistics_dashboard_clean'), 'raw_data_logistics_dashboard_clean'[scan_X41] = "Y"), [Total Shipments], 0)
		formatString: 0.0%

	measure 'Scan X42 Rate' = DIVIDE(CALCULATE(COUNTROWS('raw_data_logistics_dashboard_clean'), 'raw_data_logistics_dashboard_clean'[scan_X42] = "Y"), [Total Shipments], 0)
		formatString: 0.0%

	measure 'Contact Rate (per 1K)' = DIVIDE([Total Contacts] * 1000, [Total Shipments], 0)
		formatString: 0.0

	measure 'Total Concessions' = CALCULATE(COUNTROWS('raw_data_logistics_dashboard_clean'), KEEPFILTERS(NOT(ISBLANK('raw_data_logistics_dashboard_clean'[concession_bucket_l1])) && 'raw_data_logistics_dashboard_clean'[concession_bucket_l1] <> ""))
		formatString: #,0
```
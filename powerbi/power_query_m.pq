// ============================================================================
// Power Query M Script - Load Star Schema from Processed CSVs (or Oracle DB)
// Update pDataFolder parameter to your local data/processed path
// ============================================================================

// Parameter: pDataFolder = "C:\Users\Testing\Desktop\HCL Project\Personal-Expence-Tracker\data\processed\"

// 1. FACT_EXPENSES
let
    Source = Csv.Document(File.Contents(pDataFolder & "fact_expenses.csv"), [Delimiter=",", Columns=16, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(PromotedHeaders, {
        {"EXPENSE_SK", Int64.Type},
        {"TXN_ID", type text},
        {"DATE_KEY", Int64.Type},
        {"POST_DATE_KEY", Int64.Type},
        {"YEAR_MONTH", type text},
        {"CATEGORY_ID", Int64.Type},
        {"ACCOUNT_ID", Int64.Type},
        {"MERCHANT_RAW", type text},
        {"MERCHANT_CLEAN", type text},
        {"TXN_TYPE", type text},
        {"GROSS_AMOUNT", Currency.Type},
        {"REFUND_AMOUNT", Currency.Type},
        {"NET_AMOUNT", Currency.Type},
        {"IS_UNCATEGORISED", type text},
        {"IS_MONTH_END_BOUNDARY", type text},
        {"SOURCE_FILE", type text}
    })
in
    Typed

// Alternative Oracle Direct Import (replace Csv.Document above if connecting live to Oracle):
// Source = Oracle.Database("localhost:1521/XEPDB1", [HierarchicalNavigation=true]),
// Schema = Source{[Schema="YOUR_USER"]}[Data],
// FactTable = Schema{[Name="FACT_EXPENSES"]}[Data]

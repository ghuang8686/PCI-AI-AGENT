-- Drop and recreate the insurance_policies table
DROP TABLE IF EXISTS insurance_policies;

CREATE TABLE insurance_policies (
    "policyNumber"                 TEXT,
    "transactionType"              TEXT,
    "transactionNumber"            TEXT,
    "lineOfBusinessStandardCode"   TEXT,
    "riskClassStandardCode"        TEXT,
    "transactionDatetime"          TIMESTAMP,
    "transactionDate"              DATE,
    "termEffectiveDate"            DATE,
    "termExpiryDate"               DATE,
    "episodeEffectiveDate"         DATE,
    "writtenPremiumAmount"         NUMERIC,
    "province"                     TEXT,
    "postalCode"                   TEXT,
    "loyaltyDate"                  DATE
);

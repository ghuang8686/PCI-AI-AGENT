-- Drop and recreate the insurance_customers table
DROP TABLE IF EXISTS insurance_customers;

CREATE TABLE insurance_customers (
    "policyNumber"           TEXT,
    "genderCode"             TEXT,
    "age"                    NUMERIC,
    "maritalStatusCode"      TEXT,
    "preferredLanguageCode"  TEXT,
    "cityName"               TEXT,
    "postalCode"             TEXT,
    "provinceStandardCode"   TEXT,
    "termEffectiveDate"      DATE,
    "termExpiryDate"         DATE,
    "hashedPhoneNumber"      TEXT,
    "hashedEmail"            TEXT,
    "accountNumber"          TEXT,
    "policyType"             TEXT
);

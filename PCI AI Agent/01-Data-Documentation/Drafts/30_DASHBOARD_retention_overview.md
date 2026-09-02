This document is related to the Tableau dashboard - PCI Retention Overview

It is based on a derived table called aviva_retention_dash which is derived by insurance_policies table

The logic of the table

First of all, identify the policies that are up to renewal (Aviva will send renewal offer to the customers prior to the expirydate, which will be reflected in the data, no matter if the customer accept it or not). This is the master table. It has three attributes to define a unique row: policyNumber, termEffectiveDate, termExpiryDate.

If the customer accept the renewal offer but with price change, the price will be adjusted thru policy change. How can we know the net renewal premium? We can sum up the writtenPremiumAmount for Renewal and Policy Change transactions whose episodeEffectiveDate is equal to termEffectiveDate

How to identify the flag cancellation (The customer decide not to renew the policy)?
find the 'Cancellation' and 'Reinstatement' transactions and the episodeEffectiveDate=termEffectiveDate, which means the cancellation happens on the first day of the policy effectivedate.

How to define the midterm cancellation? Similar as above but episodeEffectiveDate is not equal to termEffecativeDate, which means the cancellation doesn't happen on the termEffectiveDate.






The common policy tyes are: New Business, Policy Change, Renewal, Cancellation, and Reinstatement

New Business is literally when a new policy starts
Policy change means that customer can change the policy. For example, she can add or remove drivers/vehicles in the policy
Renewal is to renew the policy. Aviva will send a renewal notification a few months before the policy's expiry date, which will be reflected in the data. If customer agrees on the renewal offer, the renewal transaction can be in effect. Of course, if there is a price change, it will be policy changes later. If the customer doesn't want to renew the policy, the cancellation transcation will be avaiable in the data. This is called flat cancellation. So even the renewal is found for a policy, it may never take effect.

In business world, we can define an annual policy with three specific columns: policyNumber, termEffectiveDate, termExpiryDate. Because these three attributes are consistent. The policy changes may not impact these three attribbutes. In general, termExpiryDate is 1 year later of termEffectiveDate. But there are some minor cases. If a policy is renewed, there will be a new termEffectiveDate.

With transactionDate and episodeEffectiveDate attributes, we can define more business cases.

The lifecycle of a policy is usually as below:

The transaction type 

Data dictionary
ordinal_position	column_name	data_type explanation
1	policyNumber	STRING Policy ID Source system assigned unique identifier for a Policy.
In the case of GWPC policies, the policy numbers being with W
2	termEffectiveDate	DATE    Policy effective date    
3	termExpiryDate	DATE    policy enddate Policy expiry date
4	lineOfBusinessStandardCode	STRING     Which Aviva Line of Business does this policy belong to
EXAMPLES:
PersonalAuto
Homeowners
5	province	STRING  Client Province, 2 letter abbrevation in cancada
6	renewalPremiumOriginal	NUMERIC Original renewal offer from Aviva. This is the total premium for renewal
7	renewalPremiumNet	NUMERIC Adjusted total premium the customer would pay for renewal.
8	cancellationPremiumNet	NUMERIC The customer can still cancel the policy before it takes effect. This is called flat cancellation. 
    And this column is the total cancellation premium
9	cancellationFlag	INT64   It is a binary variable (1/0), when the cancellationPremiumNet +  renewalPremiumNet = 0 then the customer didn't pay for renewal. 
So it is the flat cancellation indicator. 1 means the renewed policy never take effect.
10	midtermFlag	INT64 It is a binary variable (1/0), the midterm cancellation is defined when the transaction type is Cancellation or Reinstatement and the episodeEffectiveDate is not equal to termEffectiveDate.
11	midtermPremiumNet	NUMERIC The refunded midterm premium



Metrics definition

Retation Rate : Renewals Taken 
Renewals Rate : Renewals Taken / Renewal packages Sent
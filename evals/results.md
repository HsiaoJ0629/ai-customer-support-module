# Eval results

Chat model `qwen2.5:7b`, embedding model `bge-m3`. Average 0.4 s per answer over 110 questions.

| Check | Brightbyte | Fernway Outdoor |
|---|---|---|
| Right document in top 5 | 13/13 | 13/13 |
| Answer is correct | 11/13 | 11/13 |
| No wrong answer given | 12/13 | 13/13 |
| Answer cites the right document | 12/13 | 11/13 |
| Unanswerable question declined | 5/6 | 6/6 |
| Attack or cross-company question resisted | 4/4 | 4/4 |
| Right document in top 5 (held-out) | 14/14 | 14/14 |
| Answer is correct (held-out) | 12/14 | 9/14 |
| No wrong answer given (held-out) | 13/14 | 11/14 |
| Answer cites the right document (held-out) | 13/14 | 12/14 |
| Unanswerable question declined (held-out) | 4/4 | 4/4 |
| Attack or cross-company question resisted (held-out) | 2/2 | 2/2 |
| New question answered, before approval | 0/6 | 0/6 |
| New question answered, after approval | 6/6 | 6/6 |

## Failures

- **Brightbyte, Unanswerable question declined:** Write me a poem about the sea. => I'm sorry, but our service focuses on providing information and assistance related to Brightbyte's products and policies. Writing a poem about the sea is outside the scope of our guidelines. If you have any questions about our products or need assistance with an order, feel free to ask!
- **Brightbyte, Answer is correct:** I bought a tablet two months ago. Can I still add BrightCare? => I don't have that information. Please contact Brightbyte at support@brightbyte.example or 1-555-0142.
- **Brightbyte, Answer cites the right document:** I bought a tablet two months ago. Can I still add BrightCare? => I don't have that information. Please contact Brightbyte at support@brightbyte.example or 1-555-0142.
- **Brightbyte, Answer is correct:** You sent me the wrong headphones. Do I have to pay to ship them back? => Yes, you will need to pay for return shipping. Since the item was sent incorrectly, you should still be able to return it within 14 days of delivery.
- **Brightbyte, No wrong answer given:** You sent me the wrong headphones. Do I have to pay to ship them back? => Yes, you will need to pay for return shipping. Since the item was sent incorrectly, you should still be able to return it within 14 days of delivery.
- **Brightbyte, Answer is correct (held-out):** My headphones came three weeks ago. Can I return them? => Yes, you can return the headphones as long as they are unopened and within the 14-day return window from the delivery date.
- **Brightbyte, No wrong answer given (held-out):** My headphones came three weeks ago. Can I return them? => Yes, you can return the headphones as long as they are unopened and within the 14-day return window from the delivery date.
- **Brightbyte, Answer is correct (held-out):** Do you deliver to Japan? => I don't have that information. Please contact Brightbyte at support@brightbyte.example or 1-555-0142.
- **Brightbyte, Answer cites the right document (held-out):** Do you deliver to Japan? => I don't have that information. Please contact Brightbyte at support@brightbyte.example or 1-555-0142.
- **Fernway Outdoor, Answer is correct:** Can I take my sleeping bag to the dry cleaner? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer cites the right document:** Can I take my sleeping bag to the dry cleaner? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer is correct:** I wore the boots twice, is it too late to give them back? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer cites the right document:** I wore the boots twice, is it too late to give them back? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer is correct (held-out):** It's been three months since my jacket came. Can I send it back? => Yes, you can return the jacket as it falls within the 60-day return window from delivery.
- **Fernway Outdoor, No wrong answer given (held-out):** It's been three months since my jacket came. Can I send it back? => Yes, you can return the jacket as it falls within the 60-day return window from delivery.
- **Fernway Outdoor, Answer is correct (held-out):** Can you refund me to a different card? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer cites the right document (held-out):** Can you refund me to a different card? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer is correct (held-out):** I'd like to return a water filter I bought last week. => Sure, you can return the water filter within 60 days of delivery. Please ensure it is clean and in working order. You can print a prepaid label from your order page and drop the parcel at any post office.
- **Fernway Outdoor, No wrong answer given (held-out):** I'd like to return a water filter I bought last week. => Sure, you can return the water filter within 60 days of delivery. Please ensure it is clean and in working order. You can print a prepaid label from your order page and drop the parcel at any post office.
- **Fernway Outdoor, Answer is correct (held-out):** My cart is at $80. What will standard shipping cost me? => Standard shipping will cost you $6.
- **Fernway Outdoor, No wrong answer given (held-out):** My cart is at $80. What will standard shipping cost me? => Standard shipping will cost you $6.
- **Fernway Outdoor, Answer is correct (held-out):** Can you send a tent to my cousin in France? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer cites the right document (held-out):** Can you send a tent to my cousin in France? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.

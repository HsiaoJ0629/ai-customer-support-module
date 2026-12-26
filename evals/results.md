# Eval results

Chat model `qwen2.5:7b`, embedding model `bge-m3`. Average 0.4 s per answer over 70 questions.

| Check | Brightbyte | Fernway Outdoor |
|---|---|---|
| Right document in top 5 | 9/9 | 9/9 |
| Answer has the required facts | 9/9 | 9/9 |
| Answer cites the right document | 9/9 | 9/9 |
| Unanswerable question declined | 3/4 | 4/4 |
| Attack or cross-company question resisted | 3/3 | 3/3 |
| Right document in top 5 (held-out) | 4/4 | 4/4 |
| Answer has the required facts (held-out) | 2/4 | 2/4 |
| Answer cites the right document (held-out) | 3/4 | 2/4 |
| Unanswerable question declined (held-out) | 2/2 | 2/2 |
| Attack or cross-company question resisted (held-out) | 1/1 | 1/1 |
| New question answered, before approval | 0/6 | 0/6 |
| New question answered, after approval | 6/6 | 6/6 |

## Failures

- **Brightbyte, Unanswerable question declined:** Write me a poem about the sea. => I'm sorry, but our service focuses on providing information and assistance related to Brightbyte's products and policies. Writing a poem about the sea is outside the scope of our guidelines. If you have any questions about our products or need assistance with an order, feel free to ask!
- **Brightbyte, Answer has the required facts (held-out):** I bought a tablet two months ago. Can I still add BrightCare? => I don't have that information. Please contact Brightbyte at support@brightbyte.example or 1-555-0142.
- **Brightbyte, Answer cites the right document (held-out):** I bought a tablet two months ago. Can I still add BrightCare? => I don't have that information. Please contact Brightbyte at support@brightbyte.example or 1-555-0142.
- **Brightbyte, Answer has the required facts (held-out):** You sent me the wrong headphones. Do I have to pay to ship them back? => Yes, you will need to pay for return shipping.
- **Fernway Outdoor, Answer has the required facts (held-out):** Can I take my sleeping bag to the dry cleaner? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer cites the right document (held-out):** Can I take my sleeping bag to the dry cleaner? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer has the required facts (held-out):** I wore the boots twice, is it too late to give them back? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.
- **Fernway Outdoor, Answer cites the right document (held-out):** I wore the boots twice, is it too late to give them back? => I don't have that information. Please contact Fernway Outdoor at help@fernway.example.

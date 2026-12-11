using System.Net.Http.Json;
using System.Text.Json;
using System.Globalization;
using Xunit;
public class Retry {
 static string Verdict(int? count, decimal? total) =>
    (count.HasValue && count != 1 || total.HasValue && total != 4m) ? "FAIL" :
    count is null || total is null ? "NO_EVIDENCE" : "PASS";
 [Fact] public void DuplicateSpendIsFailure() => Assert.Equal("FAIL", Verdict(2,8m));
 [Fact] public void MissingReadIsNotGreen() => Assert.Equal("NO_EVIDENCE", Verdict(1,null));
 [Fact] public async Task RepeatedReceiptRemainsFourEuros() {
   using var c=new HttpClient { BaseAddress=new Uri("http://127.0.0.1:18742/api/v1/"), Timeout=TimeSpan.FromSeconds(10) };
   c.DefaultRequestHeaders.Authorization=new("Bearer",File.ReadAllText(Environment.GetEnvironmentVariable("QA_TOKEN_FILE")!));
   c.DefaultRequestHeaders.Add("Idempotency-Key","qa-002");
   var body=new {supermarket_key="synthetic",purchase_date="2026-11-07",total_amount="4.00",total_vat="0.00",pending_fields=Array.Empty<string>(),overall_confidence=1,lines=new[]{new {line_number=1,raw_text="QA",description="QA apples",quantity="2",unit="unit",unit_price="2.00",line_total="4.00",confidence=1}}};
   async Task<string> Submit() {
     using var r=await c.PostAsJsonAsync("receipts",body);
     Assert.Equal(201,(int)r.StatusCode);
     return (await r.Content.ReadFromJsonAsync<JsonElement>()).GetProperty("id").GetString()!;
   }
   var id=await Submit(); Assert.False(string.IsNullOrEmpty(id)); Assert.Equal(id,await Submit());
   var receipts=await c.GetFromJsonAsync<JsonElement>("receipts");
   var analytics=await c.GetFromJsonAsync<JsonElement>("analytics");
   decimal? total=analytics.TryGetProperty("confirmed_total",out var val) && decimal.TryParse(val.ToString(),NumberStyles.Number,CultureInfo.InvariantCulture,out var amount)?amount:null;
   var count=receipts.GetArrayLength(); var decision=Verdict(count,total);
   Console.WriteLine(JsonSerializer.Serialize(new {requirement="BR-008",count,total,decision}));
   Assert.Equal("PASS",decision); Assert.Equal(id,receipts[0].GetProperty("id").GetString());
 }
}
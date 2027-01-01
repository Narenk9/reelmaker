import { S3Client, HeadBucketCommand, ListObjectsV2Command, GetBucketCorsCommand, PutObjectCommand, DeleteObjectCommand } from "@aws-sdk/client-s3";
const b = process.env.R2_BUCKET, s3 = new S3Client({ region: "auto", endpoint: `https://${process.env.R2_ACCOUNT_ID}.r2.cloudflarestorage.com`, credentials: { accessKeyId: process.env.R2_ACCESS_KEY_ID, secretAccessKey: process.env.R2_SECRET_ACCESS_KEY } });
const t = async (n, c, f = () => "ok") => { try { console.log(n, f(await s3.send(c))); } catch (e) { console.log(n, "FAILED", e.name, e.$metadata?.httpStatusCode ?? e.code ?? ""); } };
await t("bucket", new HeadBucketCommand({ Bucket: b }));
await t("list", new ListObjectsV2Command({ Bucket: b, MaxKeys: 5 }), r => `${r.KeyCount} objects`);
await t("cors", new GetBucketCorsCommand({ Bucket: b }), r => JSON.stringify(r.CORSRules));
await t("write", new PutObjectCommand({ Bucket: b, Key: "sp6/_check.txt", Body: "ok" }));
await t("delete", new DeleteObjectCommand({ Bucket: b, Key: "sp6/_check.txt" }));

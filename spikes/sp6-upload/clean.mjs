// Delete this spike's uploads only (prefix sp6/), including unfinished ones.
import { S3Client, ListObjectsV2Command, DeleteObjectCommand, ListMultipartUploadsCommand, AbortMultipartUploadCommand } from "@aws-sdk/client-s3";
const e = process.env, Bucket = e.R2_BUCKET, Prefix = "sp6/", s3 = new S3Client({ region: "auto", endpoint: `https://${e.R2_ACCOUNT_ID}.r2.cloudflarestorage.com`, credentials: { accessKeyId: e.R2_ACCESS_KEY_ID, secretAccessKey: e.R2_SECRET_ACCESS_KEY } });
const keys = async () => (await s3.send(new ListObjectsV2Command({ Bucket, Prefix }))).Contents ?? [];
const open = async () => (await s3.send(new ListMultipartUploadsCommand({ Bucket, Prefix }))).Uploads ?? [];
const k = await keys(), o = await open(), by = {}; for (const x of k) by[x.Key.split("/")[1]] = (by[x.Key.split("/")[1]] ?? 0) + 1;
console.log("found", k.length, "files", JSON.stringify(by), o.length, "unfinished");
for (const x of k) await s3.send(new DeleteObjectCommand({ Bucket, Key: x.Key })); for (const x of o) await s3.send(new AbortMultipartUploadCommand({ Bucket, Key: x.Key, UploadId: x.UploadId }));
console.log("left in sp6/:", (await keys()).length, "files,", (await open()).length, "unfinished; whole bucket:", (await s3.send(new ListObjectsV2Command({ Bucket }))).KeyCount);

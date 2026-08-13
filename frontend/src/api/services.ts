import { apiClient } from './client';
import type {
  GenerateRequest,
  GenerateResponse,
  DraftGRRequest,
  DraftGRResponse,
  FinalizeGRRequest,
  FinalizeGRResponse,
  ResolveConflictRequest,
  ResolveConflictResponse,
  UploadGRRequest,
  UploadGRResponse,
  DraftSession,
} from './types';

export const apiService = {
  // Q&A / AI Assistant Endpoint
  async generateAnswer(data: GenerateRequest): Promise<GenerateResponse> {
    const response = await apiClient.post<GenerateResponse>('/generate', data);
    return response.data;
  },

  // Create Draft GR (Form submit)
  async createDraftGR(data: DraftGRRequest): Promise<DraftGRResponse> {
    const response = await apiClient.post<DraftGRResponse>('/draft-gr', data);
    return response.data;
  },

  // Finalize Draft GR & generate official PDF
  async finalizeDraftGR(data: FinalizeGRRequest): Promise<FinalizeGRResponse> {
    const response = await apiClient.post<FinalizeGRResponse>('/draft-gr/finalize', data);
    return response.data;
  },

  // Get Draft Session by ID
  async getDraftSession(draftId: string): Promise<DraftSession> {
    const response = await apiClient.get<DraftSession>(`/draft/${draftId}`);
    return response.data;
  },

  // Upload GR Metadata & Conflict Check
  async uploadGRConflict(data: UploadGRRequest): Promise<UploadGRResponse> {
    const response = await apiClient.post<UploadGRResponse>('/conflict/upload', data);
    return response.data;
  },

  // Resolve Conflict
  async resolveConflict(data: ResolveConflictRequest): Promise<ResolveConflictResponse> {
    const response = await apiClient.post<ResolveConflictResponse>('/conflict/resolve', data);
    return response.data;
  },

  // Rerun Conflict Detection on modified draft
  async rerunConflictDetection(data: FinalizeGRRequest): Promise<DraftSession> {
    const response = await apiClient.post<DraftSession>('/conflict/rerun', data);
    return response.data;
  },

  // Get GRs dynamically filtered by Department
  async getGRsByDepartment(departmentName: string): Promise<{ department: string; count: number; grs: any[] }> {
    const response = await apiClient.get<{ department: string; count: number; grs: any[] }>(
      `/grs/department/${encodeURIComponent(departmentName)}`
    );
    return response.data;
  },

  // Get dynamic summary of all departments
  async getDepartments(): Promise<any[]> {
    const response = await apiClient.get<any[]>('/departments');
    return response.data;
  },
};
